import pytest

from maykin_api_clients.contrib.zgw import CatalogiClient
from maykin_api_clients.contrib.zgw.catalogi import (
    Catalogus,
    InformatieObjectTypeParams,
)

from ..helpers import _create_informatieobjecttype


@pytest.mark.vcr
def test_retrieve_and_list_informatieobjecttypen(
    catalogi_client: CatalogiClient, baseline_catalogus: Catalogus
):
    published = _create_informatieobjecttype(
        catalogi_client, baseline_catalogus, omschrijving="Letter"
    )
    concept = _create_informatieobjecttype(
        catalogi_client, baseline_catalogus, omschrijving="Draft", publish=False
    )

    retrieved = catalogi_client.InformatieObjectType.retrieve(uuid=published.uuid)
    assert retrieved.omschrijving == "Letter"
    assert not retrieved.concept

    page = catalogi_client.InformatieObjectType.list()
    assert [informatieobjecttype.url for informatieobjecttype in page.results] == [
        published.url
    ]

    page = catalogi_client.InformatieObjectType.list(
        params=InformatieObjectTypeParams(status="alles")
    )
    assert {informatieobjecttype.url for informatieobjecttype in page.results} == {
        published.url,
        concept.url,
    }
