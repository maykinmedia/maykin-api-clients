import pytest

from maykin_api_clients.contrib.zgw.catalogi import (
    INFORMATIEOBJECTTYPE_DETAIL,
    InformatieObjectTypeParams,
)
from maykin_api_clients.contrib.zgw.client import CatalogiClient
from maykin_api_clients.contrib.zgw.common import uuid_from_url

from ..helpers import create_informatieobjecttype, get_baseline_catalogus


@pytest.mark.vcr
def test_retrieve_and_list_informatieobjecttypen(catalogi_client: CatalogiClient):
    catalogus = get_baseline_catalogus(catalogi_client)
    published = create_informatieobjecttype(
        catalogi_client, catalogus, omschrijving="Letter"
    )
    concept = create_informatieobjecttype(
        catalogi_client, catalogus, omschrijving="Draft", publish=False
    )

    uuid = uuid_from_url(catalogi_client, published.url, INFORMATIEOBJECTTYPE_DETAIL)
    retrieved = catalogi_client.InformatieObjectType.retrieve(uuid=uuid)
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
