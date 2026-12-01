"""
Serialization of the queries and decoding of the polymorphic shapes - no HTTP.
"""

from datetime import date

import msgspec
import pytest

from maykin_api_clients.contrib.brp import (
    Persoon,
    RaadpleegMetBurgerservicenummer,
    VolledigeDatum,
    ZoekMetGeslachtsnaamEnGeboortedatum,
    ZoekMetStraatHuisnummerEnGemeenteVanInschrijving,
)
from maykin_api_clients.contrib.brp.common import (
    DatumOnbekend,
    JaarDatum,
    JaarMaandDatum,
)
from maykin_api_clients.contrib.brp.structs import (
    Adres,
    BekendeDerde,
    GezagNietTeBepalen,
    NaamVolledigeNaam,
    NationaliteitBekend,
    Staatloos,
    TijdelijkGeenGezag,
    VerblijfplaatsBuitenland,
    Voogdij,
)
from maykin_api_clients.core import UNSET, as_json


def test_query_serialization_includes_type_tag():
    query = RaadpleegMetBurgerservicenummer(
        burgerservicenummer=["999993653"], fields=["burgerservicenummer"]
    )

    assert as_json(query) == {
        "type": "RaadpleegMetBurgerservicenummer",
        "fields": ["burgerservicenummer"],
        "burgerservicenummer": ["999993653"],
    }


def test_query_serialization_camel_case_and_dates():
    query = ZoekMetGeslachtsnaamEnGeboortedatum(
        geslachtsnaam="Jansen",
        geboortedatum=date(1983, 5, 26),
        inclusief_overleden_personen=True,
        fields=["burgerservicenummer"],
    )

    assert as_json(query) == {
        "type": "ZoekMetGeslachtsnaamEnGeboortedatum",
        "fields": ["burgerservicenummer"],
        "geslachtsnaam": "Jansen",
        "geboortedatum": "1983-05-26",
        "inclusiefOverledenPersonen": True,
    }


def test_query_variant_requires_its_parameters():
    with pytest.raises(TypeError):
        ZoekMetStraatHuisnummerEnGemeenteVanInschrijving(  # pyright: ignore[reportCallIssue]
            straat="Turfmarkt", huisnummer=147, fields=["burgerservicenummer"]
        )


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (
            {"type": "Datum", "datum": "1983-05-26", "langFormaat": "26 mei 1983"},
            VolledigeDatum(datum=date(1983, 5, 26), lang_formaat="26 mei 1983"),
        ),
        (
            {
                "type": "JaarMaandDatum",
                "jaar": 1983,
                "maand": 5,
                "langFormaat": "mei 1983",
            },
            JaarMaandDatum(jaar=1983, maand=5, lang_formaat="mei 1983"),
        ),
        (
            {"type": "JaarDatum", "jaar": 1983, "langFormaat": "1983"},
            JaarDatum(jaar=1983, lang_formaat="1983"),
        ),
        (
            {"type": "DatumOnbekend", "onbekend": True, "langFormaat": "onbekend"},
            DatumOnbekend(onbekend=True, lang_formaat="onbekend"),
        ),
    ],
)
def test_decode_datum_variants(data: dict[str, object], expected: object):
    persoon = msgspec.convert({"geboorte": {"datum": data}}, type=Persoon)

    assert persoon.geboorte is not UNSET
    assert persoon.geboorte.datum == expected


def test_decode_tagged_unions():
    persoon = msgspec.convert(
        {
            "aNummer": "1234567890",
            "datumEersteInschrijvingGBA": {
                "type": "JaarDatum",
                "jaar": 1990,
                "langFormaat": "1990",
            },
            "nationaliteiten": [
                {"type": "Nationaliteit", "nationaliteit": {"code": "0001"}},
                {"type": "Staatloos"},
            ],
            "verblijfplaats": {
                "type": "VerblijfplaatsBuitenland",
                "verblijfadres": {"regel1": "Rue du Pomme 26"},
            },
            # not produced by the mock - see test_raadpleeg_met_burgerservicenummer.py
            "gezag": [
                {
                    "type": "TijdelijkGeenGezag",
                    "minderjarige": {"burgerservicenummer": "999993653"},
                    "toelichting": "Tijdelijk geen gezag",
                },
                {
                    "type": "GezagNietTeBepalen",
                    "minderjarige": {"burgerservicenummer": "999970100"},
                    "toelichting": "gezag is niet te bepalen",
                },
                {
                    "type": "Voogdij",
                    "minderjarige": {"burgerservicenummer": "999998961"},
                    "derden": [
                        {
                            "type": "BekendeDerde",
                            "burgerservicenummer": "999998572",
                            "naam": {"volledigeNaam": "Jan Jansen"},
                        }
                    ],
                },
            ],
        },
        type=Persoon,
    )

    assert persoon.a_nummer == "1234567890"
    assert persoon.datum_eerste_inschrijving_gba == JaarDatum(
        jaar=1990, lang_formaat="1990"
    )
    assert persoon.nationaliteiten is not UNSET
    assert [type(n) for n in persoon.nationaliteiten] == [
        NationaliteitBekend,
        Staatloos,
    ]
    assert isinstance(persoon.verblijfplaats, VerblijfplaatsBuitenland)
    assert persoon.gezag is not UNSET
    tijdelijk_geen_gezag, niet_te_bepalen, voogdij = persoon.gezag
    assert isinstance(tijdelijk_geen_gezag, TijdelijkGeenGezag)
    assert isinstance(niet_te_bepalen, GezagNietTeBepalen)
    assert isinstance(voogdij, Voogdij)
    assert voogdij.derden is not UNSET
    assert voogdij.derden == [
        BekendeDerde(
            burgerservicenummer="999998572",
            naam=NaamVolledigeNaam(volledige_naam="Jan Jansen"),
        )
    ]
    assert not isinstance(persoon.verblijfplaats, Adres)
