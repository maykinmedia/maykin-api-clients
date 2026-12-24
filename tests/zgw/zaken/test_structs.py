from datetime import UTC, date, datetime
from uuid import UUID

import msgspec
import pytest

from maykin_api_clients.contrib.zgw.common import PaginatedResponseBody
from maykin_api_clients.contrib.zgw.zaken import NatuurlijkPersoonRol, Rol, Zaak

ROL = {
    "url": "http://example.com/zaken/api/v1/rollen/1",
    "uuid": "a4ef6bc4-1ea1-4a2d-8f8f-a6d4b2d5c1b9",
    "zaak": "http://example.com/zaken/api/v1/zaken/1",
    "betrokkene": "",
    "roltype": "http://example.com/catalogi/api/v1/roltypen/1",
    "omschrijving": "Applicant",
    "omschrijvingGeneriek": "initiator",
    "roltoelichting": "",
    "registratiedatum": "2026-02-01T09:00:00Z",
    "indicatieMachtiging": "",
    "contactpersoonRol": None,
    "statussen": [],
    "beginGeldigheid": None,
    "eindeGeldigheid": None,
}


@pytest.fixture
def zaak() -> Zaak:
    return Zaak(
        url="http://example.com/zaken/api/v1/zaken/1",
        uuid=UUID("d6a1c2e0-3b4f-4c5d-9e8f-0a1b2c3d4e5f"),
        bronorganisatie="517439943",
        zaaktype="http://example.com/catalogi/api/v1/zaaktypen/1",
        verantwoordelijke_organisatie="517439943",
        registratiedatum=date(2026, 2, 1),
        startdatum=date(2026, 2, 1),
        einddatum=None,
        laatst_gemuteerd=datetime(2026, 2, 1, 9, 0, tzinfo=UTC),
        vertrouwelijkheidaanduiding="openbaar",
        betalingsindicatie_weergave="",
        deelzaken=[],
        eigenschappen=[],
        rollen=[],
        status=None,
        zaakinformatieobjecten=[],
        zaakobjecten=[],
        archiefstatus="nog_te_archiveren",
        resultaat=None,
    )


@pytest.mark.parametrize(
    ("einddatum", "expected"),
    [(None, False), (date(2026, 2, 10), True)],
    ids=["open", "closed"],
)
def test_zaak_is_closed_when_it_has_an_end_date(
    zaak: Zaak, einddatum: date | None, expected: bool
):
    zaak.einddatum = einddatum

    assert zaak.is_closed is expected


def test_rollen_other_than_medewerkers_are_accepted():
    """
    Another system may have added the applicant to the case. Listing roles shouldn't
    break on that.
    """
    data = {
        **ROL,
        "betrokkeneType": "natuurlijk_persoon",
        "betrokkeneIdentificatie": {"inpBsn": "111222333"},
    }

    page = msgspec.convert(
        {"count": 1, "next": None, "previous": None, "results": [data]},
        type=PaginatedResponseBody[Rol],
    )

    rol = page.results[0]
    assert isinstance(rol, NatuurlijkPersoonRol)
    assert rol.betrokkene_type == "natuurlijk_persoon"
    assert rol.betrokkene_identificatie == {"inpBsn": "111222333"}


def test_zaak_zaaktype_uuid_from_the_url(zaak: Zaak):
    zaak.zaaktype = "http://example.com/catalogi/api/v1/zaaaktypen/6f3e2b1a-9c8d-4e7f-a6b5-c4d3e2f1a0b9"
    assert zaak.zaaktype_uuid == UUID("6f3e2b1a-9c8d-4e7f-a6b5-c4d3e2f1a0b9")
