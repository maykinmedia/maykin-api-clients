"""
Client for the Haal Centraal BRP API Personen (v2).

See ``specs/brp/personen.yaml`` for the OpenAPI specification.
"""

from .client import BRP_PROEFOMGEVING_URL, BRPClient
from .common import (
    BadRequestFoutbericht,
    Datum,
    DatumOnbekend,
    Foutbericht,
    JaarDatum,
    JaarMaandDatum,
    VolledigeDatum,
    Waardetabel,
)
from .queries import (
    RaadpleegMetBurgerservicenummer,
    ZoekMetAdresseerbaarObjectIdentificatie,
    ZoekMetGeslachtsnaamEnGeboortedatum,
    ZoekMetNaamEnGemeenteVanInschrijving,
    ZoekMetNummeraanduidingIdentificatie,
    ZoekMetPostcodeEnHuisnummer,
    ZoekMetStraatHuisnummerEnGemeenteVanInschrijving,
)
from .structs import (
    GezagPersoonBeperkt,
    Persoon,
    PersoonBeperkt,
    RaadpleegMetBurgerservicenummerResponse,
    ZoekMetAdresseerbaarObjectIdentificatieResponse,
    ZoekMetGeslachtsnaamEnGeboortedatumResponse,
    ZoekMetNaamEnGemeenteVanInschrijvingResponse,
    ZoekMetNummeraanduidingIdentificatieResponse,
    ZoekMetPostcodeEnHuisnummerResponse,
    ZoekMetStraatHuisnummerEnGemeenteVanInschrijvingResponse,
)

__all__ = [
    "BRP_PROEFOMGEVING_URL",
    "BRPClient",
    "BadRequestFoutbericht",
    "Datum",
    "DatumOnbekend",
    "Foutbericht",
    "GezagPersoonBeperkt",
    "JaarDatum",
    "JaarMaandDatum",
    "Persoon",
    "PersoonBeperkt",
    "RaadpleegMetBurgerservicenummer",
    "RaadpleegMetBurgerservicenummerResponse",
    "VolledigeDatum",
    "Waardetabel",
    "ZoekMetAdresseerbaarObjectIdentificatie",
    "ZoekMetAdresseerbaarObjectIdentificatieResponse",
    "ZoekMetGeslachtsnaamEnGeboortedatum",
    "ZoekMetGeslachtsnaamEnGeboortedatumResponse",
    "ZoekMetNaamEnGemeenteVanInschrijving",
    "ZoekMetNaamEnGemeenteVanInschrijvingResponse",
    "ZoekMetNummeraanduidingIdentificatie",
    "ZoekMetNummeraanduidingIdentificatieResponse",
    "ZoekMetPostcodeEnHuisnummer",
    "ZoekMetPostcodeEnHuisnummerResponse",
    "ZoekMetStraatHuisnummerEnGemeenteVanInschrijving",
    "ZoekMetStraatHuisnummerEnGemeenteVanInschrijvingResponse",
]
