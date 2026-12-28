import pytest
from dateutil.relativedelta import relativedelta

from maykin_api_clients.contrib.zgw import CatalogiClient
from maykin_api_clients.contrib.zgw.catalogi import (
    Catalogus,
    CatalogusCreate,
    ZaakTypeParams,
)

from ..helpers import (
    RSIN,
    VALID_FROM,
    _create_concept_zaaktype,
    _create_published_zaaktype,
)


@pytest.mark.vcr
def test_create_and_publish_zaaktype(
    catalogi_client: CatalogiClient, baseline_catalogus: Catalogus
):
    setup = _create_published_zaaktype(catalogi_client, baseline_catalogus)

    zaaktype = setup.zaaktype
    assert not zaaktype.concept
    assert zaaktype.identificatie == "TEST-CASE-TYPE"
    assert zaaktype.begin_geldigheid == VALID_FROM
    assert set(zaaktype.statustypen) == {st.url for st in setup.statustypen}
    assert zaaktype.resultaattypen == [setup.resultaattype.url]
    assert zaaktype.roltypen == [setup.roltype.url]
    assert zaaktype.informatieobjecttypen == [setup.informatieobjecttype.url]


@pytest.mark.vcr
def test_list_zaaktypen(catalogi_client: CatalogiClient, baseline_catalogus: Catalogus):
    concept = _create_concept_zaaktype(
        catalogi_client, baseline_catalogus, identificatie="CONCEPT"
    )
    published = _create_published_zaaktype(catalogi_client, baseline_catalogus).zaaktype

    # concepts are hidden by default
    page = catalogi_client.ZaakType.list()
    assert page.count == 1
    assert page.results[0].url == published.url
    assert page.results[0].doorlooptijd == relativedelta(days=30)

    page = catalogi_client.ZaakType.list(params=ZaakTypeParams(status="concept"))
    assert [zaaktype.url for zaaktype in page.results] == [concept.url]


@pytest.mark.vcr
def test_list_zaaktypen_filtered_by_catalogus(
    catalogi_client: CatalogiClient, baseline_catalogus: Catalogus
):
    published = _create_published_zaaktype(catalogi_client, baseline_catalogus).zaaktype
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
def test_retrieve_zaaktype_by_url(
    catalogi_client: CatalogiClient, baseline_catalogus: Catalogus
):
    zaaktype = _create_published_zaaktype(catalogi_client, baseline_catalogus).zaaktype

    retrieved = catalogi_client.ZaakType.retrieve(uuid=zaaktype.uuid)

    assert retrieved == zaaktype
