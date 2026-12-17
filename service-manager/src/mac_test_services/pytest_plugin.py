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

Starting a stack and (re-)creating its baseline happens in a session-scoped fixture
(``_open_zaak_service``...). Pytest sets up higher-scoped fixtures first, so this is
done before pytest-recording's function-scoped (autouse) ``vcr`` fixture installs the
cassette - otherwise the seeders' HTTP requests would be replayed from (or recorded
into) the cassette of whichever test happens to need the service first.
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
        self._started: list[Service] = []
        self._started_db: SharedDatabase | None = None

    def prepare(self, name: str) -> Service:
        """
        Make sure the stack is running with a current baseline (when live).

        Must not run while a VCR cassette is active, the seeders make HTTP requests.
        Pytest caches the outcome of the session-scoped fixtures calling this, so
        it runs (and fails) once per service.
        """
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
            pytest.fail(str(exc), pytrace=False)
        return service

    def get(self, service: Service) -> ServiceHandle:
        """
        The handle to the prepared service, reset to the baseline when live.
        """
        if self.mode == "off":
            return service.handle
        service.reset()
        return replace(service.handle, _reset=service.reset)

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


# Session-scoped, so that the stacks are prepared before the VCR cassette is installed.


@pytest.fixture(scope="session")
def _open_zaak_service(service_session: ServiceSession) -> Service:
    return service_session.prepare("open-zaak")


@pytest.fixture(scope="session")
def _open_klant_service(service_session: ServiceSession) -> Service:
    return service_session.prepare("open-klant")


@pytest.fixture(scope="session")
def _open_product_service(service_session: ServiceSession) -> Service:
    return service_session.prepare("open-product")


@pytest.fixture(scope="session")
def _open_forms_service(service_session: ServiceSession) -> Service:
    return service_session.prepare("open-forms")


@pytest.fixture
def open_zaak(
    service_session: ServiceSession, _open_zaak_service: Service
) -> ServiceHandle:
    """The open-zaak service, reset to its baseline for every test."""
    return service_session.get(_open_zaak_service)


@pytest.fixture
def open_klant(
    service_session: ServiceSession, _open_klant_service: Service
) -> ServiceHandle:
    """The open-klant service, reset to its baseline for every test."""
    return service_session.get(_open_klant_service)


@pytest.fixture
def open_product(
    service_session: ServiceSession, _open_product_service: Service
) -> ServiceHandle:
    """The open-product service, reset to its baseline for every test."""
    return service_session.get(_open_product_service)


@pytest.fixture
def open_forms(
    service_session: ServiceSession, _open_forms_service: Service
) -> ServiceHandle:
    """The open-forms service, reset to its baseline for every test."""
    return service_session.get(_open_forms_service)
