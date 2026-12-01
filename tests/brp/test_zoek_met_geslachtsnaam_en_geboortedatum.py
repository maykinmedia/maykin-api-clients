"""
Tests of ``client.Personen.zoek_met_geslachtsnaam_en_geboortedatum``,
against the BRP personen mock (see ``conftest.py``).

Record cassettes with ``docker compose up -d brp-personen-mock`` and
``pytest tests/brp --record-mode=once``.

Uses the test persons of the proefomgeving test set, with their data as served by the
mock (see ``data.py``).
"""

from datetime import date
from typing import assert_type

import pytest

from maykin_api_clients.contrib.brp import (
    BRPClient,
    PersoonBeperkt,
    VolledigeDatum,
    ZoekMetGeslachtsnaamEnGeboortedatum,
)
from maykin_api_clients.contrib.brp.common import InvalidParam
from maykin_api_clients.core import (
    UNSET,
    ClientResponseError,
    UnsetType,
)

from .data import (
    ALLEENWONEND_GEBOORTEDATUM,
    ALLEENWONEND_GESLACHTSNAAM,
    ALLEENWONEND_STRAAT,
    ALLEENWONEND_VOORNAMEN,
    BSN_ADELLIJK_PREDICAAT,
    BSN_ALLEENWONEND,
    BSN_OVERLEDEN,
    OVERLEDEN_GEBOORTEDATUM,
    OVERLEDEN_GESLACHTSNAAM,
    PREDICAAT_GEBOORTEDATUM,
    PREDICAAT_GESLACHTSNAAM,
    PREDICAAT_VOORVOEGSEL,
    ZOEK_FIELDS,
    params_validation_error_factory,
)
from .utils import (
    bsns,
    raadpleeg,
)

pytestmark = [pytest.mark.vcr]


def test_zoek_met_geslachtsnaam_en_geboortedatum(brp_client: BRPClient):
    persoon = raadpleeg(
        brp_client, BSN_ALLEENWONEND, fields=["naam.geslachtsnaam", "geboorte.datum"]
    )
    assert persoon.naam is not UNSET and persoon.naam.geslachtsnaam is not UNSET
    assert persoon.geboorte is not UNSET
    assert isinstance(persoon.geboorte.datum, VolledigeDatum)

    response = brp_client.Personen.zoek_met_geslachtsnaam_en_geboortedatum(
        query=ZoekMetGeslachtsnaamEnGeboortedatum(
            geslachtsnaam=persoon.naam.geslachtsnaam,
            geboortedatum=persoon.geboorte.datum.datum,
            fields=["burgerservicenummer"],
        )
    )

    assert response.personen is not UNSET
    assert BSN_ALLEENWONEND in {p.burgerservicenummer for p in response.personen}


GESLACHTSNAAM_PATTERN = (
    r"^[a-zA-Z0-9À-ž \.\-\']{1,200}$|^[a-zA-Z0-9À-ž \.\-\']{3,199}\*{1}$"
)


def test_wildcard_requires_three_letters(brp_client: BRPClient):
    with pytest.raises(ClientResponseError) as exc_info:
        brp_client.Personen.zoek_met_geslachtsnaam_en_geboortedatum(
            query=ZoekMetGeslachtsnaamEnGeboortedatum(
                geslachtsnaam="J*",
                geboortedatum=date(1985, 12, 1),
                fields=["burgerservicenummer"],
            )
        )

    exc = exc_info.value
    assert exc.status_code == 400
    assert exc.body == params_validation_error_factory(
        InvalidParam(
            name="geslachtsnaam",
            code="pattern",
            reason=f"Waarde voldoet niet aan patroon {GESLACHTSNAAM_PATTERN}.",
        )
    )


def zoek(
    client: BRPClient,
    geslachtsnaam: str = ALLEENWONEND_GESLACHTSNAAM,
    geboortedatum: date = ALLEENWONEND_GEBOORTEDATUM,
    *,
    fields: list[str] | None = None,
    voornamen: str | UnsetType = UNSET,
    voorvoegsel: str | UnsetType = UNSET,
    geslacht: str | UnsetType = UNSET,
    inclusief_overleden_personen: bool | UnsetType = UNSET,
):
    return client.Personen.zoek_met_geslachtsnaam_en_geboortedatum(
        query=ZoekMetGeslachtsnaamEnGeboortedatum(
            geslachtsnaam=geslachtsnaam,
            geboortedatum=geboortedatum,
            voornamen=voornamen,
            voorvoegsel=voorvoegsel,
            geslacht=geslacht,
            inclusief_overleden_personen=inclusief_overleden_personen,
            fields=fields or ["burgerservicenummer"],
        )
    )


def test_returns_limited_persoon(brp_client: BRPClient):
    response = zoek(brp_client, fields=ZOEK_FIELDS)

    assert response.personen is not UNSET
    [persoon] = response.personen
    assert_type(persoon, PersoonBeperkt)
    assert persoon.burgerservicenummer == BSN_ALLEENWONEND
    assert persoon.naam is not UNSET
    assert persoon.naam.volledige_naam == "Suzanne Moulin"
    assert persoon.geboorte is not UNSET
    assert isinstance(persoon.geboorte.datum, VolledigeDatum)
    assert persoon.geboorte.datum.datum == ALLEENWONEND_GEBOORTEDATUM
    assert persoon.adressering is not UNSET
    assert persoon.adressering.adresregel1 is not UNSET
    assert ALLEENWONEND_STRAAT in persoon.adressering.adresregel1


@pytest.mark.parametrize(
    "geslachtsnaam",
    [
        pytest.param("moulin", id="case-insensitive"),
        pytest.param("Mou*", id="wildcard"),
    ],
)
def test_geslachtsnaam_matching(brp_client: BRPClient, geslachtsnaam: str):
    response = zoek(brp_client, geslachtsnaam=geslachtsnaam)

    assert BSN_ALLEENWONEND in bsns(response.personen)


def test_voorvoegsel(brp_client: BRPClient):
    response = zoek(
        brp_client,
        geslachtsnaam=PREDICAAT_GESLACHTSNAAM,
        geboortedatum=PREDICAAT_GEBOORTEDATUM,
        voorvoegsel=PREDICAAT_VOORVOEGSEL,
    )

    assert bsns(response.personen) == {BSN_ADELLIJK_PREDICAAT}


@pytest.mark.parametrize(
    ("voornamen", "found"),
    [
        pytest.param(ALLEENWONEND_VOORNAMEN, True, id="matching"),
        pytest.param("Xyzzy", False, id="not-matching"),
    ],
)
def test_voornamen_filter(brp_client: BRPClient, voornamen: str, found: bool):
    response = zoek(brp_client, voornamen=voornamen)

    assert (BSN_ALLEENWONEND in bsns(response.personen)) is found


@pytest.mark.parametrize(
    ("geslacht", "found"),
    [
        pytest.param("V", True, id="matching"),
        pytest.param("M", False, id="not-matching"),
    ],
)
def test_geslacht_filter(brp_client: BRPClient, geslacht: str, found: bool):
    response = zoek(brp_client, geslacht=geslacht)

    assert (BSN_ALLEENWONEND in bsns(response.personen)) is found


@pytest.mark.parametrize(
    ("inclusief_overleden_personen", "found"),
    [
        pytest.param(UNSET, False, id="default"),
        pytest.param(True, True, id="inclusief-overleden"),
    ],
)
def test_overleden_personen(
    brp_client: BRPClient,
    inclusief_overleden_personen: bool | UnsetType,
    found: bool,
):
    response = zoek(
        brp_client,
        geslachtsnaam=OVERLEDEN_GESLACHTSNAAM,
        geboortedatum=OVERLEDEN_GEBOORTEDATUM,
        inclusief_overleden_personen=inclusief_overleden_personen,
    )

    assert (BSN_OVERLEDEN in bsns(response.personen)) is found


def test_no_results(brp_client: BRPClient):
    # unlike KvK, no results is a regular (empty) response
    response = zoek(
        brp_client, geslachtsnaam="Bestaatniet", geboortedatum=date(1900, 1, 1)
    )

    assert not bsns(response.personen)
