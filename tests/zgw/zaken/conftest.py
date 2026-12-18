import pytest

from maykin_api_clients.contrib.zgw import CatalogiClient
from maykin_api_clients.contrib.zgw.catalogi import Catalogus

from ..helpers import PublishedZaakType, _create_published_zaaktype


@pytest.fixture
def published_zaaktype(
    catalogi_client: CatalogiClient, baseline_catalogus: Catalogus
) -> PublishedZaakType:
    return _create_published_zaaktype(catalogi_client, baseline_catalogus)
