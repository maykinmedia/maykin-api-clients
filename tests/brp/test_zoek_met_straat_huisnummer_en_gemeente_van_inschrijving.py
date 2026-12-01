"""
Tests of ``client.Personen.zoek_met_straat_huisnummer_en_gemeente_van_inschrijving``,
against the BRP personen mock (see ``conftest.py``).

Record cassettes with ``docker compose up -d brp-personen-mock`` and
``pytest tests/brp --record-mode=once``.

Uses the test persons of the proefomgeving test set, with their data as served by the
mock (see ``data.py``).
"""

import pytest

from maykin_api_clients.contrib.brp import (
    BRPClient,
    ZoekMetStraatHuisnummerEnGemeenteVanInschrijving,
)
from maykin_api_clients.contrib.brp.structs import (
    Adres,
)
from maykin_api_clients.core import UNSET, ClientResponseError

from .data import (
    ALLEENWONEND_GEMEENTE,
    ALLEENWONEND_HUISNUMMER,
    BSN_ALLEENWONEND,
)
from .utils import assert_params_validation_error, bsns, raadpleeg

pytestmark = [pytest.mark.vcr]


def test_zoek_met_straat_huisnummer_en_gemeente_van_inschrijving(
    brp_client: BRPClient,
):
    persoon = raadpleeg(
        brp_client,
        BSN_ALLEENWONEND,
        fields=["verblijfplaats", "gemeenteVanInschrijving"],
    )
    assert isinstance(persoon.verblijfplaats, Adres)
    verblijfadres = persoon.verblijfplaats.verblijfadres
    assert verblijfadres is not UNSET
    assert verblijfadres.officiele_straatnaam is not UNSET
    assert verblijfadres.huisnummer is not UNSET
    assert persoon.gemeente_van_inschrijving is not UNSET
    assert persoon.gemeente_van_inschrijving.code is not UNSET

    response = (
        brp_client.Personen.zoek_met_straat_huisnummer_en_gemeente_van_inschrijving(
            query=ZoekMetStraatHuisnummerEnGemeenteVanInschrijving(
                straat=verblijfadres.officiele_straatnaam,
                huisnummer=verblijfadres.huisnummer,
                gemeente_van_inschrijving=persoon.gemeente_van_inschrijving.code,
                fields=["burgerservicenummer"],
            )
        )
    )

    assert response.personen is not UNSET
    assert BSN_ALLEENWONEND in {p.burgerservicenummer for p in response.personen}


def zoek(client: BRPClient, straat: str):
    return client.Personen.zoek_met_straat_huisnummer_en_gemeente_van_inschrijving(
        query=ZoekMetStraatHuisnummerEnGemeenteVanInschrijving(
            straat=straat,
            huisnummer=ALLEENWONEND_HUISNUMMER,
            gemeente_van_inschrijving=ALLEENWONEND_GEMEENTE,
            fields=["burgerservicenummer"],
        )
    )


def test_straat_wildcard(brp_client: BRPClient):
    # the wildcard requires at least 7 characters
    response = zoek(brp_client, straat="Boterdi*")

    assert BSN_ALLEENWONEND in bsns(response.personen)


def test_straat_wildcard_too_short(brp_client: BRPClient):
    with pytest.raises(ClientResponseError) as exc_info:
        zoek(brp_client, straat="Boter*")

    assert_params_validation_error(exc_info.value, name="straat", code="pattern")
