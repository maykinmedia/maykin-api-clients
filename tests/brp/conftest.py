from collections.abc import Iterator

import pytest

from maykin_api_clients.contrib.brp import BRPClient

# The BRP personen mock from docker-compose.yml - start it with
# ``docker compose up -d brp-personen-mock`` before (re-)recording cassettes.
BRP_MOCK_URL = "http://localhost:5010/haalcentraal/api/brp/"


@pytest.fixture(scope="session")
def brp_client() -> Iterator[BRPClient]:
    with BRPClient(base_url=BRP_MOCK_URL) as client:
        yield client
