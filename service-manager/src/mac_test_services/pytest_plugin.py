"""
Pytest integration of the service manager.

Request a service through its fixture (``open_zaak``, ``open_klant``,
``open_product``, ``open_forms``). Each test gets a :class:`ServiceHandle` and, when
running against a live stack, a database reset to the baseline.

``--services=off`` (default)
    No docker - the tests replay their VCR cassettes.
``--services=reuse``
    Use stacks that are already running (``mac-test-services up ...``).
    Fastest feedback loop.
``--services=auto``
    Start the stacks the selected tests need and stop the ones started by this run
    afterwards (unless ``--keep-services``) - and the shared Postgres cluster, if this
    run started it.

Recording cassettes (``--record-mode`` other than ``none``) requires live services.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from typing import Literal

import pytest

from .database import SharedDatabase
from .definitions import SERVICES, DockerDirNotFound, check_docker_dir
from .handle import ServiceHandle
from .service import Service, ServiceNotRunning

type Mode = Literal["off", "reuse", "auto"]


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("service-manager", "test service stacks")
    group.addoption(
        "--services",
        choices=("off", "reuse", "auto"),
        default="off",
        help=(
            "Run the tests against live service stacks: 'reuse' running stacks or "
            "start them 'auto'matically. Default: 'off' (replay VCR cassettes)."
        ),
    )
    group.addoption(
        "--keep-services",
        action="store_true",
        help="Leave the stacks started by --services=auto running.",
    )


def _mode(config: pytest.Config) -> Mode:
    match config.getoption("--services"):
        case "off" | "reuse" | "auto" as mode:
            return mode
        case mode:
            raise pytest.UsageError(f"Invalid --services={mode}")


def pytest_configure(config: pytest.Config) -> None:
    mode = _mode(config)
    record_mode = config.getoption("--record-mode", default="none")
    if mode == "off" and record_mode not in (None, "none"):
        raise pytest.UsageError(
            f"--record-mode={record_mode} requires live services, add "
            "--services=reuse (start them with `mac-test-services up <name>`) or "
            "--services=auto."
        )


class ServiceSession:
    """
    The services used by the test session.
    """

    def __init__(self, mode: Mode, *, keep: bool) -> None:
        self.mode: Mode = mode
        self.keep = keep
        self._services: dict[str, Service] = {}
        self._started: list[Service] = []
        self._started_db: SharedDatabase | None = None
        self._failed: dict[str, str] = {}

    def get(self, name: str) -> ServiceHandle:
        """
        The handle to the service, reset to the baseline when live.
        """
        service = self._services.get(name)
        if service is None:
            service = self._prepare(name)
        if self.mode == "off":
            return service.handle
        service.reset()
        return replace(service.handle, _reset=service.reset)

    def _prepare(self, name: str) -> Service:
        if error := self._failed.get(name):
            pytest.fail(error, pytrace=False)

        service = Service(SERVICES[name])
        try:
            match self.mode:
                case "off":
                    pass
                case "auto" if not service.is_running():
                    check_docker_dir()
                    if self._started_db is None and not service.db.is_running():
                        self._started_db = service.db
                    service.up()
                    self._started.append(service)
                case _:
                    check_docker_dir()
                    service.ensure_baseline()
        except (ServiceNotRunning, DockerDirNotFound) as exc:
            self._failed[name] = str(exc)
            pytest.fail(str(exc), pytrace=False)

        self._services[name] = service
        return service

    def close(self) -> None:
        if self.keep:
            return
        for service in self._started:
            service.down()
        if self._started_db is not None:
            self._started_db.down()


@pytest.fixture(scope="session")
def service_session(pytestconfig: pytest.Config) -> Iterator[ServiceSession]:
    session = ServiceSession(
        _mode(pytestconfig), keep=bool(pytestconfig.getoption("--keep-services"))
    )
    yield session
    session.close()


def _service_fixture(name: str):
    @pytest.fixture(name=name.replace("-", "_"))
    def fixture(service_session: ServiceSession) -> ServiceHandle:
        return service_session.get(name)

    fixture.__doc__ = f"The {name} service, reset to its baseline for every test."
    return fixture


open_zaak = _service_fixture("open-zaak")
open_klant = _service_fixture("open-klant")
open_product = _service_fixture("open-product")
open_forms = _service_fixture("open-forms")
