from datetime import UTC, datetime

import pytest

from maykin_api_clients.contrib.zgw import ZakenClient
from maykin_api_clients.contrib.zgw.zaken import (
    ResultaatCreate,
    ResultaatParams,
    StatusCreate,
    Zaak,
)

from ..helpers import PublishedZaakType
from .helpers import _create_zaak


@pytest.fixture
def zaak_with_initial_status(
    zaken_client: ZakenClient, published_zaaktype: PublishedZaakType
):
    received = published_zaaktype.statustypen[0]
    zaak = _create_zaak(zaken_client, published_zaaktype, omschrijving="Results")
    zaken_client.Status.create(
        payload=StatusCreate(
            zaak=zaak.url,
            statustype=received.url,
            datum_status_gezet=datetime(2026, 2, 1, 9, 0, tzinfo=UTC),
            statustoelichting="Request received",
        )
    )
    return zaak


@pytest.mark.vcr
def test_resultaten(
    zaken_client: ZakenClient,
    published_zaaktype: PublishedZaakType,
    zaak_with_initial_status: Zaak,
):
    assert zaak_with_initial_status.resultaat is None
    assert zaak_with_initial_status.resultaat_uuid is None
    created_resultaat = zaken_client.Resultaat.create(
        payload=ResultaatCreate(
            resultaattype=published_zaaktype.resultaattype.url,
            zaak=zaak_with_initial_status.url,
            toelichting="Result set in test",
        )
    )

    resultaat = zaken_client.Resultaat.retrieve(uuid=created_resultaat.uuid)

    assert resultaat.url == created_resultaat.url
    assert resultaat.toelichting == "Result set in test"
    assert resultaat.resultaattype_uuid == published_zaaktype.resultaattype.uuid

    # refresh the case
    zaak = zaken_client.Zaak.retrieve(uuid=zaak_with_initial_status.uuid)
    assert zaak.resultaat == resultaat.url
    assert zaak.resultaat_uuid == resultaat.uuid


@pytest.mark.vcr
def test_list_resultaten(
    zaken_client: ZakenClient,
    published_zaaktype: PublishedZaakType,
):
    zaak1 = _create_zaak(zaken_client, published_zaaktype, omschrijving="First")
    zaak2 = _create_zaak(zaken_client, published_zaaktype, omschrijving="Second")

    result1, result2 = [
        zaken_client.Resultaat.create(
            payload=ResultaatCreate(
                resultaattype=published_zaaktype.resultaattype.url,
                zaak=zaak1.url,
                toelichting="",
            )
        ),
        zaken_client.Resultaat.create(
            payload=ResultaatCreate(
                resultaattype=published_zaaktype.resultaattype.url,
                zaak=zaak2.url,
            )
        ),
    ]

    all_results = zaken_client.Resultaat.list()

    assert all_results.count == 2
    assert len(all_results.results) == 2
    assert {r.uuid for r in all_results.results} == {result1.uuid, result2.uuid}

    filtered = zaken_client.Resultaat.list(params=ResultaatParams(zaak=zaak1.url))

    assert filtered.count == 1
    assert filtered.results[0].uuid == result1.uuid
