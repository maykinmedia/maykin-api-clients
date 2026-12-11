import pytest

from maykin_api_clients.contrib.zgw.catalogi import CATALOGUS_DETAIL
from maykin_api_clients.contrib.zgw.client import CatalogiClient
from maykin_api_clients.contrib.zgw.common import uuid_from_url

from ..helpers import get_baseline_catalogus


@pytest.mark.vcr
def test_retrieve_catalogus(catalogi_client: CatalogiClient):
    catalogus = get_baseline_catalogus(catalogi_client)

    uuid = uuid_from_url(catalogi_client, catalogus.url, CATALOGUS_DETAIL)
    retrieved = catalogi_client.Catalogus.retrieve(uuid=uuid)

    assert retrieved == catalogus
    assert retrieved.domein == "TEST"
