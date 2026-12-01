"""
The search queries (request bodies) of ``POST /personen``.

The spec declares the valid combinations of search parameters as a tagged union on
``type``. Each variant is its own class with the required parameters as required
attributes, so invalid combinations can't be expressed - and has its own operation on
:class:`~.resources.PersonenResource`.
"""

from collections.abc import Sequence
from datetime import date

from maykin_api_clients.core import UNSET, UnsetType

from .common import BRPStruct


class BasePersonenQuery(BRPStruct, tag_field="type"):
    fields: Sequence[str]
    """
    The (dot-separated) paths of the fields to return, e.g. ``"naam.voornamen"``.
    Between 1 and 130 fields.

    Only request what you need and what you're authorized for. The automatically
    provided fields (``inOnderzoek``, ``geheimhoudingPersoonsgegevens``,
    ``opschortingBijhouding``, ``rni`` and ``verificatie``) must not be requested.
    """

    # NOTE: the spec declares the optional ``gemeenteVanInschrijving`` (4 digits) on the
    # base query. It's defined per variant instead, because two variants require it - a
    # required field can't override an optional one (dataclass semantics).


class RaadpleegMetBurgerservicenummer(
    BasePersonenQuery, tag="RaadpleegMetBurgerservicenummer"
):
    burgerservicenummer: Sequence[str]  # 1-20 BSNs of 9 digits
    gemeente_van_inschrijving: str | UnsetType = UNSET  # 4 digits


class ZoekMetGeslachtsnaamEnGeboortedatum(
    BasePersonenQuery, tag="ZoekMetGeslachtsnaamEnGeboortedatum"
):
    geslachtsnaam: str
    geboortedatum: date
    inclusief_overleden_personen: bool | UnsetType = UNSET
    geslacht: str | UnsetType = UNSET  # M, V or O (case-insensitive)
    voorvoegsel: str | UnsetType = UNSET
    voornamen: str | UnsetType = UNSET
    gemeente_van_inschrijving: str | UnsetType = UNSET  # 4 digits


class ZoekMetNaamEnGemeenteVanInschrijving(
    BasePersonenQuery, tag="ZoekMetNaamEnGemeenteVanInschrijving"
):
    geslachtsnaam: str
    voornamen: str
    gemeente_van_inschrijving: str  # 4 digits
    inclusief_overleden_personen: bool | UnsetType = UNSET
    geslacht: str | UnsetType = UNSET  # M, V or O (case-insensitive)
    voorvoegsel: str | UnsetType = UNSET


class ZoekMetPostcodeEnHuisnummer(BasePersonenQuery, tag="ZoekMetPostcodeEnHuisnummer"):
    postcode: str
    huisnummer: int
    inclusief_overleden_personen: bool | UnsetType = UNSET
    huisletter: str | UnsetType = UNSET
    huisnummertoevoeging: str | UnsetType = UNSET
    geboortedatum: date | UnsetType = UNSET
    geslachtsnaam: str | UnsetType = UNSET
    gemeente_van_inschrijving: str | UnsetType = UNSET  # 4 digits


class ZoekMetStraatHuisnummerEnGemeenteVanInschrijving(
    BasePersonenQuery, tag="ZoekMetStraatHuisnummerEnGemeenteVanInschrijving"
):
    straat: str
    huisnummer: int
    gemeente_van_inschrijving: str  # 4 digits
    inclusief_overleden_personen: bool | UnsetType = UNSET
    huisletter: str | UnsetType = UNSET
    huisnummertoevoeging: str | UnsetType = UNSET


class ZoekMetNummeraanduidingIdentificatie(
    BasePersonenQuery, tag="ZoekMetNummeraanduidingIdentificatie"
):
    nummeraanduiding_identificatie: str  # 16 digits
    inclusief_overleden_personen: bool | UnsetType = UNSET
    gemeente_van_inschrijving: str | UnsetType = UNSET  # 4 digits


class ZoekMetAdresseerbaarObjectIdentificatie(
    BasePersonenQuery, tag="ZoekMetAdresseerbaarObjectIdentificatie"
):
    adresseerbaar_object_identificatie: str  # 16 digits
    inclusief_overleden_personen: bool | UnsetType = UNSET
    gemeente_van_inschrijving: str | UnsetType = UNSET  # 4 digits
