import pytest
from dateutil.relativedelta import relativedelta

from maykin_api_clients.contrib.zgw import CatalogiClient
from maykin_api_clients.contrib.zgw.catalogi import (
    Catalogus,
    ResultaatTypeParams,
)

from ..helpers import _create_published_zaaktype


@pytest.mark.vcr
def test_retrieve_and_list_resultaattypen(
    catalogi_client: CatalogiClient, baseline_catalogus: Catalogus
):
    setup = _create_published_zaaktype(catalogi_client, baseline_catalogus)

    retrieved = catalogi_client.ResultaatType.retrieve(uuid=setup.resultaattype.uuid)
    assert retrieved.omschrijving == "Handled"
    assert retrieved.archiefnominatie == "vernietigen"
    assert retrieved.brondatum_archiefprocedure is not None
    assert retrieved.brondatum_archiefprocedure.afleidingswijze == "afgehandeld"
    assert isinstance(retrieved.procestermijn, relativedelta | None)

    page = catalogi_client.ResultaatType.list(
        params=ResultaatTypeParams(zaaktype=setup.zaaktype.url)
    )
    assert [resultaattype.url for resultaattype in page.results] == [
        setup.resultaattype.url
    ]
