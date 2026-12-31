from datetime import date

import pytest

from maykin_api_clients.contrib.zgw import ZakenClient
from maykin_api_clients.contrib.zgw.zaken import ZaakCreate, ZaakParams

from ..helpers import RSIN, PublishedZaakType
from .helpers import _create_zaak


@pytest.mark.vcr
def test_create_and_retrieve_zaak(
    zaken_client: ZakenClient, published_zaaktype: PublishedZaakType
):
    zaak = zaken_client.Zaak.create(
        payload=ZaakCreate(
            zaaktype=published_zaaktype.zaaktype.url,
            bronorganisatie=RSIN,
            verantwoordelijke_organisatie=RSIN,
            startdatum=date(2026, 2, 1),
            omschrijving="Broken street light",
        )
    )

    assert zaak.identificatie
    assert zaak.zaaktype == published_zaaktype.zaaktype.url
    assert zaak.startdatum == date(2026, 2, 1)
    assert zaak.status is None
    assert zaak.einddatum is None

    retrieved = zaken_client.Zaak.retrieve(uuid=zaak.uuid)
    assert retrieved.omschrijving == "Broken street light"
    assert retrieved.zaaktype_uuid == published_zaaktype.zaaktype.uuid
    assert retrieved.status_uuid is None


@pytest.mark.vcr
def test_list_zaken(zaken_client: ZakenClient, published_zaaktype: PublishedZaakType):
    first = _create_zaak(zaken_client, published_zaaktype, omschrijving="First")
    second = _create_zaak(zaken_client, published_zaaktype, omschrijving="Second")

    page = zaken_client.Zaak.list()
    assert page.count == 2
    assert {zaak.url for zaak in page.results} == {first.url, second.url}

    page = zaken_client.Zaak.list(params=ZaakParams(identificatie=second.identificatie))
    assert [zaak.url for zaak in page.results] == [second.url]


@pytest.mark.vcr
def test_list_zaken_paginated(
    zaken_client: ZakenClient, published_zaaktype: PublishedZaakType
):
    for omschrijving in ("First", "Second", "Third"):
        _create_zaak(zaken_client, published_zaaktype, omschrijving=omschrijving)

    page = zaken_client.Zaak.list(params=ZaakParams(page_size=2))
    assert page.count == 3
    assert len(page.results) == 2
    assert page.next is not None

    page = zaken_client.Zaak.list(params=ZaakParams(page_size=2, page=2))
    assert len(page.results) == 1
    assert page.next is None
