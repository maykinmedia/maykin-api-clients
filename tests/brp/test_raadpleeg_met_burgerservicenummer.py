"""
Tests of ``client.Personen.raadpleeg_met_burgerservicenummer``,
against the BRP personen mock (see ``conftest.py``).

Record cassettes with ``docker compose up -d brp-personen-mock`` and
``pytest tests/brp --record-mode=once``.

The test persons are taken from the proefomgeving test set (see ``data.py``).
"""

from typing import assert_type

import pytest

from maykin_api_clients.contrib.brp import (
    BRPClient,
    DatumOnbekend,
    JaarDatum,
    JaarMaandDatum,
    RaadpleegMetBurgerservicenummer,
    RaadpleegMetBurgerservicenummerResponse,
    VolledigeDatum,
)
from maykin_api_clients.contrib.brp.common import InvalidParam
from maykin_api_clients.contrib.brp.structs import (
    Adres,
    BehandeldAlsNederlander,
    EenhoofdigOuderlijkGezag,
    GezamenlijkGezag,
    Locatie,
    NationaliteitOnbekend,
    OnbekendeDerde,
    Staatloos,
    VastgesteldNietNederlander,
    VerblijfplaatsBuitenland,
    Voogdij,
)
from maykin_api_clients.core import UNSET, ClientResponseError

from .data import (
    ALL_FIELDS,
    BSN_ADELLIJK_PREDICAAT,
    BSN_ADELLIJKE_TITEL,
    BSN_ALLEENWONEND,
    BSN_BEHANDELD_ALS_NEDERLANDER,
    BSN_EUROPEES_KIESRECHT,
    BSN_GEBOORTEDATUM_ONBEKEND,
    BSN_GEBOORTEJAAR_BEKEND,
    BSN_GEBOORTEJAAR_EN_MAAND_BEKEND,
    BSN_GEEMIGREERD,
    BSN_GEHEIMHOUDING,
    BSN_GEHUWD_MET_KINDEREN,
    BSN_GESCHEIDEN,
    BSN_IN_ONDERZOEK,
    BSN_LOCATIEBESCHRIJVING,
    BSN_MINDERJARIGE_MOEDER,
    BSN_NATIONALITEIT_ONBEKEND,
    BSN_ONDER_CURATELE,
    BSN_ONDER_VOOGDIJ,
    BSN_OVERLEDEN,
    BSN_RNI_STAATLOOS,
    BSN_UITGESLOTEN_VAN_KIESRECHT,
    BSN_VASTGESTELD_NIET_NEDERLANDER,
    BSN_VERBLIJFSTITEL,
    TEST_PERSONEN,
    params_validation_error_factory,
)
from .utils import raadpleeg

pytestmark = [pytest.mark.vcr]


#
# Raadplegen
#


def test_raadpleeg_met_burgerservicenummer(brp_client: BRPClient):
    response = brp_client.Personen.raadpleeg_met_burgerservicenummer(
        query=RaadpleegMetBurgerservicenummer(
            burgerservicenummer=[BSN_ALLEENWONEND], fields=["burgerservicenummer"]
        )
    )

    assert_type(response, RaadpleegMetBurgerservicenummerResponse)
    assert response.personen is not UNSET
    assert [p.burgerservicenummer for p in response.personen] == [BSN_ALLEENWONEND]


def test_raadpleeg_multiple(brp_client: BRPClient):
    bsns = [BSN_ALLEENWONEND, BSN_GEHUWD_MET_KINDEREN]
    response = brp_client.Personen.raadpleeg_met_burgerservicenummer(
        query=RaadpleegMetBurgerservicenummer(
            burgerservicenummer=bsns, fields=["burgerservicenummer"]
        )
    )

    assert response.personen is not UNSET
    assert {p.burgerservicenummer for p in response.personen} == set(bsns)


@pytest.mark.parametrize("bsn", TEST_PERSONEN)
def test_raadpleeg_all_fields(brp_client: BRPClient, bsn: str):
    persoon = raadpleeg(brp_client, bsn, fields=ALL_FIELDS)

    # decoding the full persoon is the main assertion - the BSN is a string, also
    # with a leading zero
    assert persoon.burgerservicenummer == bsn


def test_only_requested_fields_are_returned(brp_client: BRPClient):
    persoon = raadpleeg(brp_client, BSN_ALLEENWONEND, fields=["naam.geslachtsnaam"])

    assert persoon.burgerservicenummer is UNSET
    assert persoon.naam is not UNSET
    assert persoon.naam.geslachtsnaam is not UNSET
    assert persoon.naam.voornamen is UNSET


#
# Polymorphic shapes - the tagged unions decode into their variants
#


@pytest.mark.parametrize(
    ("bsn", "datum_type"),
    [
        pytest.param(BSN_ALLEENWONEND, VolledigeDatum, id="volledig"),
        pytest.param(BSN_GEBOORTEJAAR_EN_MAAND_BEKEND, JaarMaandDatum, id="jaar-maand"),
        pytest.param(BSN_GEBOORTEJAAR_BEKEND, JaarDatum, id="jaar"),
        pytest.param(BSN_GEBOORTEDATUM_ONBEKEND, DatumOnbekend, id="onbekend"),
    ],
)
def test_datum_variants(brp_client: BRPClient, bsn: str, datum_type: type):
    persoon = raadpleeg(brp_client, bsn, fields=["geboorte.datum"])

    assert persoon.geboorte is not UNSET
    assert isinstance(persoon.geboorte.datum, datum_type)


@pytest.mark.parametrize(
    ("bsn", "nationaliteit_type"),
    [
        pytest.param(BSN_RNI_STAATLOOS, Staatloos, id="staatloos"),
        pytest.param(
            BSN_BEHANDELD_ALS_NEDERLANDER,
            BehandeldAlsNederlander,
            id="behandeld-als-nederlander",
        ),
        pytest.param(
            BSN_VASTGESTELD_NIET_NEDERLANDER,
            VastgesteldNietNederlander,
            id="vastgesteld-niet-nederlander",
        ),
        pytest.param(
            BSN_NATIONALITEIT_ONBEKEND,
            NationaliteitOnbekend,
            id="nationaliteit-onbekend",
        ),
    ],
)
def test_nationaliteit_variants(
    brp_client: BRPClient, bsn: str, nationaliteit_type: type
):
    persoon = raadpleeg(brp_client, bsn, fields=["nationaliteiten"])

    assert persoon.nationaliteiten is not UNSET
    assert any(isinstance(n, nationaliteit_type) for n in persoon.nationaliteiten)


@pytest.mark.parametrize(
    ("bsn", "verblijfplaats_type"),
    [
        pytest.param(BSN_ALLEENWONEND, Adres, id="adres"),
        pytest.param(BSN_GEEMIGREERD, VerblijfplaatsBuitenland, id="buitenland"),
        pytest.param(BSN_LOCATIEBESCHRIJVING, Locatie, id="locatie"),
    ],
)
def test_verblijfplaats_variants(
    brp_client: BRPClient, bsn: str, verblijfplaats_type: type
):
    persoon = raadpleeg(brp_client, bsn, fields=["verblijfplaats"])

    assert isinstance(persoon.verblijfplaats, verblijfplaats_type)


@pytest.mark.parametrize(
    ("bsn", "gezag_type"),
    [
        pytest.param(BSN_ONDER_VOOGDIJ, Voogdij, id="voogdij"),
        pytest.param(
            BSN_MINDERJARIGE_MOEDER, EenhoofdigOuderlijkGezag, id="eenhoofdig"
        ),
        pytest.param(BSN_MINDERJARIGE_MOEDER, GezamenlijkGezag, id="gezamenlijk"),
    ],
)
def test_gezag_variants(brp_client: BRPClient, bsn: str, gezag_type: type):
    persoon = raadpleeg(brp_client, bsn, fields=["gezag"])

    assert persoon.gezag is not UNSET
    assert any(isinstance(relatie, gezag_type) for relatie in persoon.gezag)


def test_gezag_onbekende_derde(brp_client: BRPClient):
    persoon = raadpleeg(brp_client, BSN_MINDERJARIGE_MOEDER, fields=["gezag"])

    assert persoon.gezag is not UNSET
    gezamenlijk_gezag = [
        relatie for relatie in persoon.gezag if isinstance(relatie, GezamenlijkGezag)
    ]
    assert [type(relatie.derde) for relatie in gezamenlijk_gezag] == [OnbekendeDerde]


#
# Special cases from the test set
#


def test_overleden(brp_client: BRPClient):
    persoon = raadpleeg(brp_client, BSN_OVERLEDEN, fields=["overlijden"])

    assert persoon.overlijden is not UNSET
    assert persoon.overlijden.datum is not UNSET


def test_in_onderzoek(brp_client: BRPClient):
    # the inOnderzoek indications are provided automatically with the requested data
    persoon = raadpleeg(brp_client, BSN_IN_ONDERZOEK, fields=ALL_FIELDS)

    in_onderzoek = [
        persoon.in_onderzoek,
        persoon.naam is not UNSET and persoon.naam.in_onderzoek,
        persoon.geboorte is not UNSET and persoon.geboorte.in_onderzoek,
        persoon.verblijfplaats is not UNSET and persoon.verblijfplaats.in_onderzoek,
        *[
            ouder.in_onderzoek
            for ouder in (persoon.ouders if persoon.ouders is not UNSET else [])
        ],
        *[
            partner.in_onderzoek
            for partner in (persoon.partners if persoon.partners is not UNSET else [])
        ],
    ]
    assert any(value not in (UNSET, False) for value in in_onderzoek)


@pytest.mark.parametrize(
    ("bsn", "soort"),
    [
        pytest.param(BSN_ADELLIJKE_TITEL, "titel", id="titel"),
        pytest.param(BSN_ADELLIJK_PREDICAAT, "predicaat", id="predicaat"),
    ],
)
def test_adellijke_titel_predicaat(brp_client: BRPClient, bsn: str, soort: str):
    persoon = raadpleeg(brp_client, bsn, fields=["naam"])

    assert persoon.naam is not UNSET
    assert persoon.naam.adellijke_titel_predicaat is not UNSET
    assert persoon.naam.adellijke_titel_predicaat.soort == soort


def test_ontbonden_huwelijk(brp_client: BRPClient):
    persoon = raadpleeg(brp_client, BSN_GESCHEIDEN, fields=["partners"])

    assert persoon.partners is not UNSET
    assert any(
        partner.ontbinding_huwelijk_partnerschap is not UNSET
        for partner in persoon.partners
    )


def test_kiesrecht(brp_client: BRPClient):
    europees = raadpleeg(
        brp_client, BSN_EUROPEES_KIESRECHT, fields=["europeesKiesrecht"]
    )
    uitgesloten = raadpleeg(
        brp_client, BSN_UITGESLOTEN_VAN_KIESRECHT, fields=["uitsluitingKiesrecht"]
    )

    assert europees.europees_kiesrecht is not UNSET
    assert europees.europees_kiesrecht.aanduiding is not UNSET
    assert uitgesloten.uitsluiting_kiesrecht is not UNSET
    assert uitgesloten.uitsluiting_kiesrecht.uitgesloten_van_kiesrecht is True


def test_verblijfstitel(brp_client: BRPClient):
    persoon = raadpleeg(brp_client, BSN_VERBLIJFSTITEL, fields=["verblijfstitel"])

    assert persoon.verblijfstitel is not UNSET
    assert persoon.verblijfstitel.aanduiding is not UNSET


def test_onder_curatele(brp_client: BRPClient):
    persoon = raadpleeg(
        brp_client, BSN_ONDER_CURATELE, fields=["indicatieCurateleRegister"]
    )

    assert persoon.indicatie_curatele_register is True


def test_geheimhouding_is_provided_automatically(brp_client: BRPClient):
    persoon = raadpleeg(brp_client, BSN_GEHEIMHOUDING, fields=["burgerservicenummer"])

    assert persoon.geheimhouding_persoonsgegevens is True


#
# Errors
#


@pytest.mark.parametrize(
    ("query", "invalid_param"),
    [
        pytest.param(
            RaadpleegMetBurgerservicenummer(
                burgerservicenummer=[BSN_ALLEENWONEND], fields=["bestaatNiet"]
            ),
            InvalidParam(
                name="fields[0]",
                code="fields",
                reason="Parameter bevat een niet bestaande veldnaam.",
            ),
            id="unknown-field",
        ),
        pytest.param(
            RaadpleegMetBurgerservicenummer(
                burgerservicenummer=["12345678"], fields=["burgerservicenummer"]
            ),
            InvalidParam(
                name="burgerservicenummer[0]",
                code="pattern",
                reason="Waarde voldoet niet aan patroon ^[0-9]{9}$.",
            ),
            id="bsn-8-digits",
        ),
        pytest.param(
            RaadpleegMetBurgerservicenummer(
                burgerservicenummer=[BSN_ALLEENWONEND] * 21,
                fields=["burgerservicenummer"],
            ),
            InvalidParam(
                name="burgerservicenummer",
                code="maxItems",
                reason="Array bevat meer dan 20 items.",
            ),
            id="more-than-20-bsns",
        ),
        pytest.param(
            RaadpleegMetBurgerservicenummer(
                burgerservicenummer=[BSN_ALLEENWONEND], fields=[]
            ),
            InvalidParam(
                name="fields",
                code="minItems",
                reason="Array bevat minder dan 1 items.",
            ),
            id="no-fields",
        ),
    ],
)
def test_invalid_raadpleeg_query(
    brp_client: BRPClient,
    query: RaadpleegMetBurgerservicenummer,
    invalid_param: InvalidParam,
):
    # the query classes only enforce the required parameters, not the patterns and
    # limits of their values - the API validates those
    with pytest.raises(ClientResponseError) as exc_info:
        brp_client.Personen.raadpleeg_met_burgerservicenummer(query=query)

    exc = exc_info.value
    assert exc.status_code == 400
    assert exc.body == params_validation_error_factory(invalid_param)
