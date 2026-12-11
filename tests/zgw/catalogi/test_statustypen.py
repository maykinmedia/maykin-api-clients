import pytest

from maykin_api_clients.contrib.zgw.catalogi import (
    STATUSTYPE_DETAIL,
    StatusTypeParams,
)
from maykin_api_clients.contrib.zgw.client import CatalogiClient
from maykin_api_clients.contrib.zgw.common import uuid_from_url

from ..helpers import create_published_zaaktype


@pytest.mark.vcr
def test_retrieve_and_list_statustypen(catalogi_client: CatalogiClient):
    setup = create_published_zaaktype(catalogi_client)
    received, in_progress, closed = setup.statustypen

    uuid = uuid_from_url(catalogi_client, closed.url, STATUSTYPE_DETAIL)
    retrieved = catalogi_client.StatusType.retrieve(uuid=uuid)
    assert retrieved.omschrijving == "Closed"
    assert retrieved.volgnummer == 3
    assert retrieved.is_eindstatus
    uuid = uuid_from_url(catalogi_client, received.url, STATUSTYPE_DETAIL)
    assert not catalogi_client.StatusType.retrieve(uuid=uuid).is_eindstatus
    assert retrieved.zaaktype == setup.zaaktype.url

    page = catalogi_client.StatusType.list(
        params=StatusTypeParams(zaaktype=setup.zaaktype.url)
    )
    assert page.count == 3
    assert {statustype.url for statustype in page.results} == {
        received.url,
        in_progress.url,
        closed.url,
    }
