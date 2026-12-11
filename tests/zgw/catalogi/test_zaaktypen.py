import pytest

from maykin_api_clients.contrib.zgw.catalogi import (
    ZAAKTYPE_DETAIL,
    CatalogusCreate,
    ZaakTypeParams,
)
from maykin_api_clients.contrib.zgw.client import CatalogiClient
from maykin_api_clients.contrib.zgw.common import uuid_from_url

from ..helpers import (
    RSIN,
    VALID_FROM,
    create_concept_zaaktype,
    create_published_zaaktype,
    get_baseline_catalogus,
)


@pytest.mark.vcr
def test_create_and_publish_zaaktype(catalogi_client: CatalogiClient):
    setup = create_published_zaaktype(catalogi_client)

    zaaktype = setup.zaaktype
    assert not zaaktype.concept
    assert zaaktype.identificatie == "TEST-CASE-TYPE"
    assert zaaktype.begin_geldigheid == VALID_FROM
    assert set(zaaktype.statustypen) == {st.url for st in setup.statustypen}
    assert zaaktype.resultaattypen == [setup.resultaattype.url]
    assert zaaktype.roltypen == [setup.roltype.url]
    assert zaaktype.informatieobjecttypen == [setup.informatieobjecttype.url]


@pytest.mark.vcr
def test_list_zaaktypen(catalogi_client: CatalogiClient):
    catalogus = get_baseline_catalogus(catalogi_client)
    concept = create_concept_zaaktype(
        catalogi_client, catalogus, identificatie="CONCEPT"
    )
    published = create_published_zaaktype(catalogi_client, catalogus).zaaktype

    # concepts are hidden by default
    page = catalogi_client.ZaakType.list()
    assert page.count == 1
    assert page.results[0].url == published.url

    page = catalogi_client.ZaakType.list(params=ZaakTypeParams(status="concept"))
    assert [zaaktype.url for zaaktype in page.results] == [concept.url]


@pytest.mark.vcr
def test_list_zaaktypen_filtered_by_catalogus(catalogi_client: CatalogiClient):
    published = create_published_zaaktype(catalogi_client).zaaktype
    other_catalogus = catalogi_client.Catalogus.create(
        payload=CatalogusCreate(
            domein="OTHER", rsin=RSIN, contactpersoon_beheer_naam="Other"
        )
    )

    page = catalogi_client.ZaakType.list(
        params=ZaakTypeParams(catalogus=published.catalogus)
    )
    assert page.count == 1

    page = catalogi_client.ZaakType.list(
        params=ZaakTypeParams(catalogus=other_catalogus.url)
    )
    assert page.count == 0


@pytest.mark.vcr
def test_retrieve_zaaktype_by_url(catalogi_client: CatalogiClient):
    zaaktype = create_published_zaaktype(catalogi_client).zaaktype

    uuid = uuid_from_url(catalogi_client, zaaktype.url, ZAAKTYPE_DETAIL)
    retrieved = catalogi_client.ZaakType.retrieve(uuid=uuid)

    assert retrieved == zaaktype
