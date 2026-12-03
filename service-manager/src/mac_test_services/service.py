"""
Lifecycle, seeding and fast resets of a single product stack.

State is kept in Postgres template databases in the shared Postgres cluster (see
:mod:`.database`), next to the product's database:

``<db>_init``
    Right after the init container ran migrations, setup-configuration and the user
    bootstrap. Tagged with the *init fingerprint* (compose config + mounted files).
``<db>_baseline``
    ``<db>_init`` plus the data created by the seeders. Tagged with the *baseline
    fingerprint* (init fingerprint + seeder source code).

Resetting restores ``<db>`` from ``<db>_baseline`` (drop + ``CREATE DATABASE ...
TEMPLATE``) and flushes redis - no Django process is involved, so it takes a fraction
of a second.
"""

from __future__ import annotations

import hashlib
import inspect
import logging
from dataclasses import dataclass, field
from typing import Literal

import msgspec

from .compose import ComposeProject
from .database import SharedDatabase
from .definitions import DOCKER_DIR, POSTGRES_DIR, SHARED_DIR, ServiceDefinition
from .handle import ServiceHandle

logger = logging.getLogger(__name__)

type Template = Literal["init", "baseline"]


class ServiceNotRunning(RuntimeError):
    pass


@dataclass
class Service:
    definition: ServiceDefinition
    db: SharedDatabase = field(default_factory=SharedDatabase)
    compose: ComposeProject = field(init=False)

    def __post_init__(self) -> None:
        self.compose = ComposeProject(
            compose_file=self.definition.compose_file,
            project_name=self.definition.project_name,
        )

    @property
    def name(self) -> str:
        return self.definition.name

    @property
    def handle(self) -> ServiceHandle:
        return ServiceHandle(
            name=self.name,
            base_url=self.definition.base_url,
            auth=self.definition.auth,
        )

    # Lifecycle

    def is_running(self) -> bool:
        web_running = any(
            container.service == "web" and container.state == "running"
            for container in self.compose.ps()
        )
        return web_running and self.db.is_running()

    def up(self, *, stream: bool = False) -> None:
        """
        Start the stack (if needed) and make sure the baseline is current.
        """
        self._check_definition()
        if (
            self.is_running()
            and self._template_fingerprint("init") == self.init_fingerprint()
        ):
            # nothing changed - avoid re-running the init container
            self.ensure_baseline(stream=stream)
            return
        if not self.db.is_running():
            self.db.up(stream=stream)
        fresh = not self.compose.ps()
        if fresh:
            # leftovers of a stack that was removed without the service manager
            self.db.drop_databases(self.definition.db_name)
        self.db.ensure_database(self.definition.db_name)
        self.compose.up(stream=stream)
        self.ensure_baseline(fresh=fresh, stream=stream)

    def down(self, *, stream: bool = False) -> None:
        """
        Remove the stack and its databases. The shared Postgres cluster keeps running.
        """
        self.compose.down(volumes=True, stream=stream)
        if self.db.is_running():
            self.db.drop_databases(self.definition.db_name)

    def ensure_baseline(self, *, fresh: bool = False, stream: bool = False) -> None:
        """
        (Re-)create the init and baseline templates if they're outdated.

        :param fresh: The stack was just created, so the database contains exactly
          what the init container set up.
        """
        if not self.is_running():
            raise ServiceNotRunning(
                f"The {self.name} stack is not running, start it with: "
                f"mac-test-services up {self.name}"
            )

        init_fingerprint = self.init_fingerprint()
        if self._template_fingerprint("init") != init_fingerprint:
            if not fresh:
                # The database may contain anything (leftovers from earlier test runs
                # or an outdated configuration) - start over from a clean slate.
                logger.warning("Re-creating the %s stack (out of date).", self.name)
                self.compose.down(volumes=True, stream=stream)
                self.db.drop_databases(self.definition.db_name)
                self.db.ensure_database(self.definition.db_name)
                self.compose.up(stream=stream)
            self._snapshot("init", init_fingerprint)

        baseline_fingerprint = self.baseline_fingerprint(init_fingerprint)
        if self._template_fingerprint("baseline") != baseline_fingerprint:
            self._restore("init")
            for seeder in self.definition.seeders:
                logger.info("Seeding %s: %s", self.name, seeder.__qualname__)
                seeder(self.handle)
            self._snapshot("baseline", baseline_fingerprint)

    def reseed(self) -> None:
        """
        Run the seeders again (from the init state) and create a new baseline.
        """
        self.db.drop_database(self._template_name("baseline"))
        self.ensure_baseline()

    def reset(self) -> None:
        """
        Restore the database to the baseline and clear the caches.
        """
        self._restore("baseline")

    # Fingerprints

    def init_fingerprint(self) -> str:
        """
        Changes when anything changes that affects the init container's result.
        """
        digest = hashlib.sha256()
        # the resolved config: images, environment, commands, inline configs...
        config = msgspec.json.decode(self.compose.config_json())
        digest.update(msgspec.json.encode(config, order="deterministic"))
        # ...which doesn't include the contents of the bind-mounted files. The shared
        # Postgres setup (extensions...) affects the init result too.
        for directory in (self.definition.directory, SHARED_DIR, POSTGRES_DIR):
            for path in sorted(directory.rglob("*")):
                if (
                    path.is_file()
                    and "__pycache__" not in path.parts
                    # documentation only
                    and path.name != "README.md"
                ):
                    digest.update(str(path.relative_to(DOCKER_DIR)).encode())
                    digest.update(path.read_bytes())
        return digest.hexdigest()

    def baseline_fingerprint(self, init_fingerprint: str) -> str:
        digest = hashlib.sha256(init_fingerprint.encode())
        for seeder in self.definition.seeders:
            digest.update(f"{seeder.__module__}.{seeder.__qualname__}".encode())
            try:
                digest.update(inspect.getsource(seeder).encode())
            except (OSError, TypeError):
                pass
        return digest.hexdigest()

    # Database operations

    def _template_name(self, template: Template) -> str:
        return f"{self.definition.db_name}_{template}"

    def _template_fingerprint(self, template: Template) -> str | None:
        return self.db.fingerprint(self._template_name(template))

    def _snapshot(self, template: Template, fingerprint: str) -> None:
        self.db.snapshot(
            self.definition.db_name,
            as_template=self._template_name(template),
            fingerprint=fingerprint,
        )

    def _restore(self, template: Template) -> None:
        self.db.restore(
            self.definition.db_name, from_template=self._template_name(template)
        )
        self.compose.exec("redis", "redis-cli", "FLUSHALL")

    # Status

    def _check_definition(self) -> None:
        """
        Catch drift between the Python definition and the compose file.
        """
        web = self.compose.config().services["web"]
        if not any(port.published == str(self.definition.port) for port in web.ports):
            raise ValueError(
                f"{self.definition.compose_file} does not publish the web service on "
                f"port {self.definition.port}."
            )
        if (db_name := web.environment.get("DB_NAME")) != self.definition.db_name:
            raise ValueError(
                f"{self.definition.compose_file} uses database {db_name!r} instead of "
                f"{self.definition.db_name!r}."
            )

    def status(self) -> dict[str, object]:
        web = next((c for c in self.compose.ps() if c.service == "web"), None)
        info: dict[str, object] = {
            "image": self.compose.config().services["web"].image,
            "url": self.definition.base_url,
            "auth": repr(self.definition.auth),
            "web": f"{web.state} ({web.health or '-'})" if web else "absent",
        }
        if web and web.state == "running" and self.db.is_running():
            init_fingerprint = self.init_fingerprint()
            info["baseline"] = (
                "current"
                if self._template_fingerprint("baseline")
                == self.baseline_fingerprint(init_fingerprint)
                else "outdated (run `up` again)"
            )
        return info
