from collections.abc import Iterator

import pytest

from mac_test_services import ServiceHandle
from maykin_api_clients.contrib.zgw.client import CatalogiClient


@pytest.fixture
def catalogi_client(open_zaak: ServiceHandle) -> Iterator[CatalogiClient]:
    with open_zaak.api_client(CatalogiClient, path="catalogi/api/v1/") as client:
        yield client
