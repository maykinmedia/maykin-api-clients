"""
Tests of ``client.Personen.zoek_met_postcode_en_huisnummer``,
against the BRP personen mock (see ``conftest.py``).

Record cassettes with ``docker compose up -d brp-personen-mock`` and
``pytest tests/brp --record-mode=once``.

Uses the test persons of the proefomgeving test set, with their data as served by the
mock (see ``data.py``).
"""

from typing import assert_type

import pytest

from maykin_api_clients.contrib.brp import (
    BRPClient,
    ZoekMetPostcodeEnHuisnummer,
    ZoekMetPostcodeEnHuisnummerResponse,
)
from maykin_api_clients.contrib.brp.structs import (
    Adres,
)
from maykin_api_clients.core import UNSET, ClientResponseError, UnsetType

from .data import (
    ALLEENWONEND_HUISNUMMER,
    ALLEENWONEND_POSTCODE,
    BSN_ALLEENWONEND,
    BSN_GEHUWD_MET_KINDEREN,
    BSN_OVERLEDEN,
    TURFMARKT_HUISNUMMER,
    TURFMARKT_POSTCODE,
)
from .utils import assert_params_validation_error, bsns, raadpleeg

pytestmark = [pytest.mark.vcr]


def test_zoek_met_postcode_en_huisnummer(brp_client: BRPClient):
    persoon = raadpleeg(brp_client, BSN_ALLEENWONEND, fields=["verblijfplaats"])
    assert isinstance(persoon.verblijfplaats, Adres)
    verblijfadres = persoon.verblijfplaats.verblijfadres
    assert verblijfadres is not UNSET
    assert verblijfadres.postcode is not UNSET
    assert verblijfadres.huisnummer is not UNSET

    response = brp_client.Personen.zoek_met_postcode_en_huisnummer(
        query=ZoekMetPostcodeEnHuisnummer(
            postcode=verblijfadres.postcode,
            huisnummer=verblijfadres.huisnummer,
            fields=["burgerservicenummer"],
        )
    )

    assert_type(response, ZoekMetPostcodeEnHuisnummerResponse)
    assert response.personen is not UNSET
    assert BSN_ALLEENWONEND in {p.burgerservicenummer for p in response.personen}


def zoek(
    client: BRPClient,
    postcode: str = TURFMARKT_POSTCODE,
    huisnummer: int = TURFMARKT_HUISNUMMER,
    *,
    geslachtsnaam: str | UnsetType = UNSET,
    inclusief_overleden_personen: bool | UnsetType = UNSET,
):
    return client.Personen.zoek_met_postcode_en_huisnummer(
        query=ZoekMetPostcodeEnHuisnummer(
            postcode=postcode,
            huisnummer=huisnummer,
            geslachtsnaam=geslachtsnaam,
            inclusief_overleden_personen=inclusief_overleden_personen,
            fields=["burgerservicenummer"],
        )
    )


def test_all_residents(brp_client: BRPClient):
    response = zoek(brp_client)

    found = bsns(response.personen)
    assert BSN_GEHUWD_MET_KINDEREN in found
    assert len(found) > 1
    # overleden persons are excluded by default
    assert BSN_OVERLEDEN not in found


def test_inclusief_overleden_personen(brp_client: BRPClient):
    response = zoek(brp_client, inclusief_overleden_personen=True)

    found = bsns(response.personen)
    assert {BSN_GEHUWD_MET_KINDEREN, BSN_OVERLEDEN} <= found


@pytest.mark.parametrize(
    "postcode",
    [
        pytest.param("3077 AW", id="with-space"),
        pytest.param("3077aw", id="lower-case"),
    ],
)
def test_postcode_formats(brp_client: BRPClient, postcode: str):
    response = zoek(brp_client, postcode=postcode, huisnummer=ALLEENWONEND_HUISNUMMER)

    assert BSN_ALLEENWONEND in bsns(response.personen)


def test_geslachtsnaam_filter(brp_client: BRPClient):
    unfiltered = bsns(zoek(brp_client).personen)
    filtered = bsns(zoek(brp_client, geslachtsnaam="Adema").personen)

    assert BSN_GEHUWD_MET_KINDEREN in filtered
    assert filtered < unfiltered


def test_other_huisnummer(brp_client: BRPClient):
    response = zoek(
        brp_client,
        postcode=ALLEENWONEND_POSTCODE,
        huisnummer=ALLEENWONEND_HUISNUMMER + 1,
    )

    assert BSN_ALLEENWONEND not in bsns(response.personen)


@pytest.mark.parametrize(
    ("postcode", "huisnummer", "name", "code"),
    [
        pytest.param("0511CA", 1, "postcode", "pattern", id="postcode-leading-zero"),
        pytest.param("2511C", 1, "postcode", "pattern", id="postcode-too-short"),
        pytest.param("2511CA", 0, "huisnummer", "minimum", id="huisnummer-zero"),
    ],
)
def test_invalid_query(
    brp_client: BRPClient, postcode: str, huisnummer: int, name: str, code: str
):
    with pytest.raises(ClientResponseError) as exc_info:
        zoek(brp_client, postcode=postcode, huisnummer=huisnummer)

    assert_params_validation_error(exc_info.value, name=name, code=code)
