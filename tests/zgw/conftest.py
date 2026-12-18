from collections.abc import Iterator

import pytest

from mac_test_services import ServiceHandle
from maykin_api_clients.contrib.zgw import CatalogiClient, ZakenClient
from maykin_api_clients.contrib.zgw.catalogi import Catalogus, CatalogusParams


@pytest.fixture
def catalogi_client(open_zaak: ServiceHandle) -> Iterator[CatalogiClient]:
    with open_zaak.api_client(CatalogiClient, path="catalogi/api/v1/") as client:
        yield client


@pytest.fixture
def zaken_client(open_zaak: ServiceHandle) -> Iterator[ZakenClient]:
    with open_zaak.api_client(ZakenClient, path="zaken/api/v1/") as client:
        yield client


@pytest.fixture
def baseline_catalogus(catalogi_client: CatalogiClient) -> Catalogus:
    """
    The catalogus the test stack is seeded with, see ``mac_test_services``.
    """
    catalogussen = catalogi_client.Catalogus.list(
        params=CatalogusParams(domein="TEST")
    ).results
    assert len(catalogussen) == 1
    return catalogussen[0]
