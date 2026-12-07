"""
The products the service manager can run, see ``docker/<name>/compose.yaml``.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from requests.auth import AuthBase

from maykin_api_clients.core import TokenAuth, ZGWAuth

if TYPE_CHECKING:
    from .handle import ServiceHandle


def _docker_dir() -> Path:
    if override := os.environ.get("MAC_TEST_SERVICES_DOCKER_DIR"):
        return Path(override).resolve()
    # <repo>/service-manager/src/mac_test_services/definitions.py
    return Path(__file__).resolve().parents[3] / "docker"


DOCKER_DIR = _docker_dir()
"""
The ``docker/`` directory of the repository. Requires an editable install, or
``MAC_TEST_SERVICES_DOCKER_DIR``.
"""
SHARED_DIR = DOCKER_DIR / "_shared"
POSTGRES_DIR = DOCKER_DIR / "postgres"
SHARED_NETWORK = "maykin-api-clients-tests"
POSTGRES_PROJECT_NAME = "mac-tests-postgres"
POSTGRES_PORT = 54320
"""
The port the shared Postgres cluster is published on (``127.0.0.1`` only) - must match
``docker/postgres/compose.yaml``.
"""


class DockerDirNotFound(RuntimeError):
    pass


def check_docker_dir() -> None:
    if not (POSTGRES_DIR / "compose.yaml").is_file():
        raise DockerDirNotFound(
            f"The compose files are not in {DOCKER_DIR}. Install mac-test-services "
            "editable (uv pip install -e ./service-manager) or set "
            "MAC_TEST_SERVICES_DOCKER_DIR to the docker/ directory of the repository."
        )


type Seeder = Callable[[ServiceHandle], None]
"""
Create baseline test data, through the API (clients).

Seeders run once after the stack is configured; their data ends up in the baseline
that every test starts from. Changing a seeder's source re-seeds automatically.
"""


@dataclass(frozen=True, kw_only=True)
class ServiceDefinition:
    name: str
    """
    The directory in ``docker/`` and the name used in the CLI.
    """
    port: int
    """
    The published port of the ``web`` service - must match the compose file.
    """
    auth: AuthBase
    """
    The API credentials, matching the setup-configuration/bootstrap in the compose file.
    """
    db_name: str
    """
    The ``DB_NAME`` in the shared Postgres cluster - must match the compose file.
    """
    seeders: Sequence[Seeder] = ()

    @property
    def directory(self) -> Path:
        return DOCKER_DIR / self.name

    @property
    def compose_file(self) -> Path:
        return self.directory / "compose.yaml"

    @property
    def project_name(self) -> str:
        return f"mac-tests-{self.name}"

    @property
    def base_url(self) -> str:
        return f"http://localhost:{self.port}/"


def seed_open_zaak_catalogus(service: ServiceHandle) -> None:
    """
    Create a catalogus, which almost everything in the Catalogi API belongs to.

    .. todo:: use the Open Zaak client once it's available.
    """
    with service.api_client(path="catalogi/api/v1/") as client:
        response = client.post(
            "catalogussen",
            json={
                "domein": "TEST",
                "rsin": "000000000",
                "contactpersoonBeheerNaam": "Test",
            },
        )
        response.raise_for_status()


OPEN_ZAAK = ServiceDefinition(
    name="open-zaak",
    port=8339,
    auth=ZGWAuth(
        client_id="test-client-id",
        secret="test-secret-for-the-maykin-api-clients-tests",
    ),
    db_name="openzaak",
    seeders=[seed_open_zaak_catalogus],
)

OPEN_KLANT = ServiceDefinition(
    name="open-klant",
    port=8338,
    auth=TokenAuth("ba9d233e95e04c4a8a661a27daffe7c9bd019067"),
    db_name="openklant",
)


def seed_open_product_themes(service: ServiceHandle) -> None:
    """
    A top-level theme, for tests that need an existing theme.

    .. todo:: use the Open Product client once it's available.
    """
    with service.api_client(path="producttypen/api/v1/") as client:
        response = client.post(
            "themas",
            json={
                "naam": "Baseline thema",
                "hoofd_thema": None,
                "producttype_uuids": [],
            },
        )
        response.raise_for_status()


OPEN_PRODUCT = ServiceDefinition(
    name="open-product",
    port=8340,
    auth=TokenAuth("75167ed1457337f6c27022ae772ba79a351b053a"),
    db_name="openproduct",
    seeders=[seed_open_product_themes],
)

OPEN_FORMS = ServiceDefinition(
    name="open-forms",
    port=8341,
    auth=TokenAuth("1a0c4a8c3b0cd2d8bf0e2f5cb2e9f3ec08a3b6c1"),
    db_name="openforms",
)

SERVICES: Mapping[str, ServiceDefinition] = {
    definition.name: definition
    for definition in (OPEN_ZAAK, OPEN_KLANT, OPEN_PRODUCT, OPEN_FORMS)
}
