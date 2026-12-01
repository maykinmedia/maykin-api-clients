"""
Tests of ``client.Personen.zoek_met_adresseerbaar_object_identificatie``,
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
    GezagPersoonBeperkt,
    ZoekMetAdresseerbaarObjectIdentificatie,
    ZoekMetAdresseerbaarObjectIdentificatieResponse,
)
from maykin_api_clients.contrib.brp.structs import (
    Adres,
)
from maykin_api_clients.core import UNSET, ClientResponseError

from .data import (
    BSN_ALLEENWONEND,
    BSN_GEHUWD_MET_KINDEREN,
    TURFMARKT_ADRESSEERBAAR_OBJECT,
)
from .utils import (
    assert_params_validation_error,
    raadpleeg,
)

pytestmark = [pytest.mark.vcr]


def test_zoek_met_adresseerbaar_object_identificatie(brp_client: BRPClient):
    persoon = raadpleeg(brp_client, BSN_ALLEENWONEND, fields=["verblijfplaats"])
    assert isinstance(persoon.verblijfplaats, Adres)
    adresseerbaar_object = persoon.verblijfplaats.adresseerbaar_object_identificatie
    assert adresseerbaar_object is not UNSET

    response = brp_client.Personen.zoek_met_adresseerbaar_object_identificatie(
        query=ZoekMetAdresseerbaarObjectIdentificatie(
            adresseerbaar_object_identificatie=adresseerbaar_object,
            fields=["burgerservicenummer"],
        )
    )

    # this search returns persons including their gezag
    assert_type(response, ZoekMetAdresseerbaarObjectIdentificatieResponse)
    assert response.personen is not UNSET
    assert BSN_ALLEENWONEND in {p.burgerservicenummer for p in response.personen}


def zoek(client: BRPClient, adresseerbaar_object_identificatie: str, fields: list[str]):
    return client.Personen.zoek_met_adresseerbaar_object_identificatie(
        query=ZoekMetAdresseerbaarObjectIdentificatie(
            adresseerbaar_object_identificatie=adresseerbaar_object_identificatie,
            fields=fields,
        )
    )


def test_includes_gezag(brp_client: BRPClient):
    response = zoek(
        brp_client, TURFMARKT_ADRESSEERBAAR_OBJECT, ["burgerservicenummer", "gezag"]
    )

    assert response.personen is not UNSET
    [persoon] = [
        p for p in response.personen if p.burgerservicenummer == BSN_GEHUWD_MET_KINDEREN
    ]
    assert_type(persoon, GezagPersoonBeperkt)
    # the parent has gezag over their minderjarige children
    assert persoon.gezag is not UNSET
    assert persoon.gezag


def test_invalid_identificatie(brp_client: BRPClient):
    # the spec excludes the default value of all zeroes
    with pytest.raises(ClientResponseError) as exc_info:
        zoek(brp_client, "0" * 16, ["burgerservicenummer"])

    assert_params_validation_error(
        exc_info.value, name="adresseerbaarObjectIdentificatie", code="pattern"
    )
