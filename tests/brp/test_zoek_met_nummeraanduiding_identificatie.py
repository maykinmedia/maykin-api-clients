"""
Tests of ``client.Personen.zoek_met_nummeraanduiding_identificatie``,
against the BRP personen mock (see ``conftest.py``).

Record cassettes with ``docker compose up -d brp-personen-mock`` and
``pytest tests/brp --record-mode=once``.

Uses the test persons of the proefomgeving test set, with their data as served by the
mock (see ``data.py``).
"""

import pytest

from maykin_api_clients.contrib.brp import (
    BRPClient,
    ZoekMetNummeraanduidingIdentificatie,
)
from maykin_api_clients.contrib.brp.structs import (
    Adres,
)
from maykin_api_clients.core import UNSET, ClientResponseError

from .data import (
    BSN_ALLEENWONEND,
    BSN_GEHUWD_MET_KINDEREN,
    TURFMARKT_NUMMERAANDUIDING,
)
from .utils import assert_params_validation_error, bsns, raadpleeg

pytestmark = [pytest.mark.vcr]


def test_zoek_met_nummeraanduiding_identificatie(brp_client: BRPClient):
    persoon = raadpleeg(brp_client, BSN_ALLEENWONEND, fields=["verblijfplaats"])
    assert isinstance(persoon.verblijfplaats, Adres)
    nummeraanduiding = persoon.verblijfplaats.nummeraanduiding_identificatie
    assert nummeraanduiding is not UNSET

    response = brp_client.Personen.zoek_met_nummeraanduiding_identificatie(
        query=ZoekMetNummeraanduidingIdentificatie(
            nummeraanduiding_identificatie=nummeraanduiding,
            fields=["burgerservicenummer"],
        )
    )

    assert response.personen is not UNSET
    assert BSN_ALLEENWONEND in {p.burgerservicenummer for p in response.personen}


def zoek(client: BRPClient, nummeraanduiding_identificatie: str):
    return client.Personen.zoek_met_nummeraanduiding_identificatie(
        query=ZoekMetNummeraanduidingIdentificatie(
            nummeraanduiding_identificatie=nummeraanduiding_identificatie,
            fields=["burgerservicenummer"],
        )
    )


def test_all_residents(brp_client: BRPClient):
    response = zoek(brp_client, TURFMARKT_NUMMERAANDUIDING)

    found = bsns(response.personen)
    assert BSN_GEHUWD_MET_KINDEREN in found
    assert len(found) > 1


def test_invalid_identificatie(brp_client: BRPClient):
    # the spec excludes the default value of all zeroes
    with pytest.raises(ClientResponseError) as exc_info:
        zoek(brp_client, "0" * 16)

    assert_params_validation_error(
        exc_info.value, name="nummeraanduidingIdentificatie", code="pattern"
    )
