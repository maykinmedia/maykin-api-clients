from datetime import UTC, datetime

import pytest

from maykin_api_clients.contrib.zgw import ZakenClient
from maykin_api_clients.contrib.zgw.zaken import StatusCreate, StatusParams

from ..helpers import PublishedZaakType
from .helpers import _create_zaak


@pytest.mark.vcr
def test_statussen(zaken_client: ZakenClient, published_zaaktype: PublishedZaakType):
    received, in_progress, _closed = published_zaaktype.statustypen
    zaak = _create_zaak(zaken_client, published_zaaktype, omschrijving="Statuses")

    first = zaken_client.Status.create(
        payload=StatusCreate(
            zaak=zaak.url,
            statustype=received.url,
            datum_status_gezet=datetime(2026, 2, 1, 9, 0, tzinfo=UTC),
            statustoelichting="Request received",
        )
    )
    second = zaken_client.Status.create(
        payload=StatusCreate(
            zaak=zaak.url,
            statustype=in_progress.url,
            datum_status_gezet=datetime(2026, 2, 2, 9, 0, tzinfo=UTC),
        )
    )

    retrieved = zaken_client.Status.retrieve(uuid=first.uuid)
    assert retrieved.statustoelichting == "Request received"
    assert retrieved.statustype == received.url
    assert retrieved.datum_status_gezet == datetime(2026, 2, 1, 9, 0, tzinfo=UTC)

    page = zaken_client.Status.list(params=StatusParams(zaak=zaak.url))
    assert page.count == 2

    page = zaken_client.Status.list(
        params=StatusParams(zaak=zaak.url, indicatie_laatst_gezette_status=True)
    )
    assert [status.url for status in page.results] == [second.url]

    zaak = zaken_client.Zaak.retrieve(uuid=zaak.uuid)
    assert zaak.status == second.url
    assert zaak.status_uuid == second.uuid
