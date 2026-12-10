import pytest

from maykin_api_clients.contrib.zgw.catalogi import (
    RESULTAATTYPE_DETAIL,
    ResultaatTypeParams,
)
from maykin_api_clients.contrib.zgw.client import CatalogiClient
from maykin_api_clients.contrib.zgw.common import uuid_from_url

from ..helpers import create_published_zaaktype


@pytest.mark.vcr
def test_retrieve_and_list_resultaattypen(catalogi_client: CatalogiClient):
    setup = create_published_zaaktype(catalogi_client)

    uuid = uuid_from_url(catalogi_client, setup.resultaattype.url, RESULTAATTYPE_DETAIL)
    retrieved = catalogi_client.ResultaatType.retrieve(uuid=uuid)
    assert retrieved.omschrijving == "Handled"
    assert retrieved.archiefnominatie == "vernietigen"
    assert retrieved.brondatum_archiefprocedure is not None
    assert retrieved.brondatum_archiefprocedure.afleidingswijze == "afgehandeld"

    page = catalogi_client.ResultaatType.list(
        params=ResultaatTypeParams(zaaktype=setup.zaaktype.url)
    )
    assert [resultaattype.url for resultaattype in page.results] == [
        setup.resultaattype.url
    ]
