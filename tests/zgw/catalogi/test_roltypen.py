import pytest

from maykin_api_clients.contrib.zgw.catalogi import ROLTYPE_DETAIL, RolTypeParams
from maykin_api_clients.contrib.zgw.client import CatalogiClient
from maykin_api_clients.contrib.zgw.common import uuid_from_url

from ..helpers import create_published_zaaktype


@pytest.mark.vcr
def test_retrieve_and_list_roltypen(catalogi_client: CatalogiClient):
    setup = create_published_zaaktype(catalogi_client)

    uuid = uuid_from_url(catalogi_client, setup.roltype.url, ROLTYPE_DETAIL)
    retrieved = catalogi_client.RolType.retrieve(uuid=uuid)
    assert retrieved.omschrijving == "Case handler"
    assert retrieved.omschrijving_generiek == "behandelaar"

    page = catalogi_client.RolType.list(
        params=RolTypeParams(
            zaaktype=setup.zaaktype.url, omschrijving_generiek="behandelaar"
        )
    )
    assert [roltype.url for roltype in page.results] == [setup.roltype.url]

    page = catalogi_client.RolType.list(
        params=RolTypeParams(omschrijving_generiek="initiator")
    )
    assert page.count == 0
