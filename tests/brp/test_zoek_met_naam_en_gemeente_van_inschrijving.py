"""
Tests of ``client.Personen.zoek_met_naam_en_gemeente_van_inschrijving``,
against the BRP personen mock (see ``conftest.py``).

Record cassettes with ``docker compose up -d brp-personen-mock`` and
``pytest tests/brp --record-mode=once``.

Uses the test persons of the proefomgeving test set, with their data as served by the
mock (see ``data.py``).
"""

import pytest

from maykin_api_clients.contrib.brp import (
    BRPClient,
    ZoekMetNaamEnGemeenteVanInschrijving,
)
from maykin_api_clients.core import UNSET, ClientResponseError

from .data import (
    ALLEENWONEND_GEMEENTE,
    ALLEENWONEND_GESLACHTSNAAM,
    ALLEENWONEND_VOORNAMEN,
    BSN_ALLEENWONEND,
)
from .utils import assert_params_validation_error, bsns, raadpleeg

pytestmark = [pytest.mark.vcr]


def test_zoek_met_naam_en_gemeente_van_inschrijving(brp_client: BRPClient):
    persoon = raadpleeg(
        brp_client,
        BSN_ALLEENWONEND,
        fields=["naam.geslachtsnaam", "naam.voornamen", "gemeenteVanInschrijving"],
    )
    assert persoon.naam is not UNSET
    assert persoon.naam.geslachtsnaam is not UNSET
    assert persoon.naam.voornamen is not UNSET
    assert persoon.gemeente_van_inschrijving is not UNSET
    assert persoon.gemeente_van_inschrijving.code is not UNSET

    response = brp_client.Personen.zoek_met_naam_en_gemeente_van_inschrijving(
        query=ZoekMetNaamEnGemeenteVanInschrijving(
            geslachtsnaam=persoon.naam.geslachtsnaam,
            voornamen=persoon.naam.voornamen,
            gemeente_van_inschrijving=persoon.gemeente_van_inschrijving.code,
            fields=["burgerservicenummer"],
        )
    )

    assert response.personen is not UNSET
    assert BSN_ALLEENWONEND in {p.burgerservicenummer for p in response.personen}


def zoek(
    client: BRPClient,
    *,
    voornamen: str = ALLEENWONEND_VOORNAMEN,
    gemeente_van_inschrijving: str = ALLEENWONEND_GEMEENTE,
):
    return client.Personen.zoek_met_naam_en_gemeente_van_inschrijving(
        query=ZoekMetNaamEnGemeenteVanInschrijving(
            geslachtsnaam=ALLEENWONEND_GESLACHTSNAAM,
            voornamen=voornamen,
            gemeente_van_inschrijving=gemeente_van_inschrijving,
            fields=["burgerservicenummer"],
        )
    )


def test_voornamen_wildcard(brp_client: BRPClient):
    response = zoek(brp_client, voornamen="Suz*")

    assert BSN_ALLEENWONEND in bsns(response.personen)


def test_other_gemeente(brp_client: BRPClient):
    # registered in Rotterdam (0599), not in Den Haag (0518)
    response = zoek(brp_client, gemeente_van_inschrijving="0518")

    assert BSN_ALLEENWONEND not in bsns(response.personen)


def test_invalid_gemeente(brp_client: BRPClient):
    with pytest.raises(ClientResponseError) as exc_info:
        zoek(brp_client, gemeente_van_inschrijving="599")

    assert_params_validation_error(
        exc_info.value, name="gemeenteVanInschrijving", code="pattern"
    )
