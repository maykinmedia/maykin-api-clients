import pytest
from dateutil.relativedelta import relativedelta

from maykin_api_clients.contrib.zgw import CatalogiClient
from maykin_api_clients.contrib.zgw.catalogi import (
    Catalogus,
    StatusTypeParams,
)

from ..helpers import _create_published_zaaktype


@pytest.mark.vcr
def test_retrieve_and_list_statustypen(
    catalogi_client: CatalogiClient, baseline_catalogus: Catalogus
):
    setup = _create_published_zaaktype(catalogi_client, baseline_catalogus)
    received, in_progress, closed = setup.statustypen

    retrieved = catalogi_client.StatusType.retrieve(uuid=closed.uuid)
    assert retrieved.omschrijving == "Closed"
    assert retrieved.volgnummer == 3
    assert retrieved.is_eindstatus
    assert not catalogi_client.StatusType.retrieve(uuid=received.uuid).is_eindstatus
    assert retrieved.zaaktype == setup.zaaktype.url
    assert isinstance(retrieved.doorlooptijd, relativedelta | None)

    page = catalogi_client.StatusType.list(
        params=StatusTypeParams(zaaktype=setup.zaaktype.url)
    )
    assert page.count == 3
    assert {statustype.url for statustype in page.results} == {
        received.url,
        in_progress.url,
        closed.url,
    }
