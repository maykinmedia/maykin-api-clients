import pytest

from maykin_api_clients.contrib.zgw import CatalogiClient
from maykin_api_clients.contrib.zgw.catalogi import Catalogus, RolTypeParams

from ..helpers import _create_published_zaaktype


@pytest.mark.vcr
def test_retrieve_and_list_roltypen(
    catalogi_client: CatalogiClient, baseline_catalogus: Catalogus
):
    setup = _create_published_zaaktype(catalogi_client, baseline_catalogus)

    retrieved = catalogi_client.RolType.retrieve(uuid=setup.roltype.uuid)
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
