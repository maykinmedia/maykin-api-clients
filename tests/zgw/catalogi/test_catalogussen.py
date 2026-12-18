import pytest

from maykin_api_clients.contrib.zgw import CatalogiClient
from maykin_api_clients.contrib.zgw.catalogi import Catalogus


@pytest.mark.vcr
def test_retrieve_catalogus(
    catalogi_client: CatalogiClient, baseline_catalogus: Catalogus
):
    retrieved = catalogi_client.Catalogus.retrieve(uuid=baseline_catalogus.uuid)

    assert retrieved == baseline_catalogus
    assert retrieved.domein == "TEST"
