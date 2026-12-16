import pytest

from maykin_api_clients.contrib.zgw import CatalogiClient

from ..helpers import get_baseline_catalogus


@pytest.mark.vcr
def test_retrieve_catalogus(catalogi_client: CatalogiClient):
    catalogus = get_baseline_catalogus(catalogi_client)

    uuid = catalogus.uuid
    retrieved = catalogi_client.Catalogus.retrieve(uuid=uuid)

    assert retrieved == catalogus
    assert retrieved.domein == "TEST"
