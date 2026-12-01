"""
Shared schema components across the KvK APIs.

The KvK APIs (Basisprofiel, Vestigingsprofiel, Zoeken...) share a number of
components, like addresses, links and the error shape. They're defined once here.
"""

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Annotated, ClassVar

import msgspec

from maykin_api_clients.core import (
    UNSET,
    BaseResource,
    BaseSchemaStruct,
    ErrorMap,
    UnsetType,
    as_params,
)
from maykin_api_clients.core.operations import ParamValue

from .dates import PartialDate, parse_optional

if TYPE_CHECKING:
    # resolves the "KvKClient" forward reference in KvKResource for type checkers
    from .client import KvKClient  # noqa: F401

# DISCUSSION: the KvK APIs are full of these *de facto* enums. Making them
# Literals would be a nice affordance, but goes beyond strict adherence to the spec -
# which is itself inconsistent: Zoeken declares enums for ``type`` and ``AdresType``,
# but Ja/Nee is never declared as one. What's our policy?
type JaNee = str
"""
KvK models boolean indicators as ``"Ja"``/``"Nee"`` strings.

The spec doesn't declare an enum, so we don't enforce a ``Literal`` either.
"""

# DISCUSSION: how deep do we go? As a "client" our job could be to just pass
# the value along. On the other hand, projects will write "parse this to a date if
# possible" helpers, and avoiding that duplication (and its pitfalls) across Maykin
# projects is one of the goals of this library. Do we offer such sugar, and if so,
# where - so it's optional but still discoverable? See also "Client users operate 100%
# in the Python domain" in docs/philosophy.rst.
#
# Current answer: opt-in sugar. The field stays a string, PartialDate (see
# ``dates.py``) parses it, exposed as properties on the struct where partial dates
# occur. Making PartialDate the field type itself would need a decoder hook mechanism
# in core (msgspec only decodes custom types through a ``dec_hook``).
type KvKDate = str
"""
Dates are formatted as ``yyyymmdd`` (e.g. ``"20120101"``), not ISO-8601.

Note: ``datumAanvang``/``datumEinde`` can contain partial dates with ``00`` for the
unknown parts, so they cannot reliably be parsed into :class:`datetime.date`. Use
:meth:`~maykin_api_clients.contrib.kvk.dates.PartialDate.parse` instead.
"""

# Identifiers with the patterns as declared in the specs. The constraints are only
# checked when decoding responses - not when constructing structs or sending query
# parameters - so only use them for response fields the spec declares a pattern for.
#
# NOTE: deliberately not ``type`` statements - msgspec handles TypeAliasType
# differently (see UnsetType in maykin_api_clients.core.structs), so keep these plain
# assignments to be sure the constraints are applied.

Rsin = Annotated[str, msgspec.Meta(pattern=r"^[0-9]{9}$")]
"""
RSIN (Rechtspersonen en Samenwerkingsverbanden Informatienummer) - 9 digits, may
contain leading zeroes.
"""

Vestigingsnummer = Annotated[str, msgspec.Meta(pattern=r"^[0-9]{12}$")]
"""
Vestigingsnummer - 12 digits.
"""


class KvKStruct(BaseSchemaStruct, rename="camel"):
    """
    Base struct for KvK schemas - the API uses camelCase attribute names.

    The ``rename`` struct config is inherited by subclasses.
    """


def as_kvk_params(params: KvKStruct | None) -> Mapping[str, ParamValue] | None:
    """
    Prepare KvK query parameters for :mod:`requests` - with JSON-style booleans.

    requests serializes ``True`` as ``"True"``, while the spec declares a JSON
    boolean -> send ``true``/``false``.

    .. todo:: consider handling this generically in
       :func:`maykin_api_clients.core.as_params`.
    """
    query = as_params(params)
    if query is None:
        return None
    return {
        key: (str(value).lower() if isinstance(value, bool) else value)
        for key, value in query.items()
    }


class Link(KvKStruct):
    rel: str | UnsetType = UNSET
    href: str | UnsetType = UNSET  # uri
    title: str | UnsetType = UNSET  # only used by Naamgeving


type Links = Sequence[Link]


class GeoData(KvKStruct):
    """
    BAG (Basisregistratie Adressen en Gebouwen) data from the kadaster.

    Only included when ``geoData=true`` is passed.
    """

    addresseerbaar_object_id: str | UnsetType = UNSET
    nummer_aanduiding_id: str | UnsetType = UNSET
    gps_latitude: float | UnsetType = UNSET
    gps_longitude: float | UnsetType = UNSET
    rijksdriehoek_x: float | UnsetType = UNSET
    rijksdriehoek_y: float | UnsetType = UNSET
    rijksdriehoek_z: float | UnsetType = UNSET


class Adres(KvKStruct):
    type: str | UnsetType = UNSET  # correspondentieadres and/or bezoekadres
    ind_afgeschermd: JaNee | UnsetType = UNSET
    volledig_adres: str | UnsetType = UNSET
    straatnaam: str | UnsetType = UNSET
    huisnummer: int | UnsetType = UNSET
    huisletter: str | UnsetType = UNSET
    huisnummer_toevoeging: str | UnsetType = UNSET
    toevoeging_adres: str | UnsetType = UNSET
    postcode: str | UnsetType = UNSET
    postbusnummer: int | UnsetType = UNSET
    plaats: str | UnsetType = UNSET
    straat_huisnummer: str | UnsetType = UNSET
    postcode_woonplaats: str | UnsetType = UNSET
    regio: str | UnsetType = UNSET
    land: str | UnsetType = UNSET
    geo_data: GeoData | UnsetType = UNSET


class Handelsnaam(KvKStruct):
    naam: str | UnsetType = UNSET
    volgorde: int | UnsetType = UNSET


class MaterieleRegistratie(KvKStruct):
    # Note: in Vestigingsprofiel these are the start/end dates of the vestiging, in
    # Basisprofiel of the onderneming.
    datum_aanvang: KvKDate | UnsetType = UNSET
    datum_einde: KvKDate | UnsetType = UNSET

    @property
    def aanvang(self) -> PartialDate | None:
        """
        :attr:`datum_aanvang` as :class:`PartialDate`, ``None`` if absent.
        """
        return parse_optional(self.datum_aanvang)

    @property
    def einde(self) -> PartialDate | None:
        """
        :attr:`datum_einde` as :class:`PartialDate`, ``None`` if absent.
        """
        return parse_optional(self.datum_einde)


class SBIActiviteit(KvKStruct):
    sbi_code: str | UnsetType = UNSET
    sbi_omschrijving: str | UnsetType = UNSET
    ind_hoofdactiviteit: JaNee | UnsetType = UNSET


class Vestiging(KvKStruct):
    """
    Full vestiging details - shared by Basisprofiel (hoofdvestiging) and
    Vestigingsprofiel.
    """

    vestigingsnummer: str | UnsetType = UNSET  # 12 digits
    kvk_nummer: str | UnsetType = UNSET  # 8 digits
    # not included in the embedded hoofdvestiging of the basisprofiel
    rsin: str | UnsetType = UNSET
    ind_non_mailing: JaNee | UnsetType = UNSET
    formele_registratiedatum: KvKDate | UnsetType = UNSET
    materiele_registratie: MaterieleRegistratie | UnsetType = UNSET
    statutaire_naam: str | UnsetType = UNSET
    eerste_handelsnaam: str | UnsetType = UNSET
    ind_hoofdvestiging: JaNee | UnsetType = UNSET
    ind_commerciele_vestiging: JaNee | UnsetType = UNSET
    voltijd_werkzame_personen: int | UnsetType = UNSET
    totaal_werkzame_personen: int | UnsetType = UNSET
    deeltijd_werkzame_personen: int | UnsetType = UNSET
    # not included in the embedded hoofdvestiging of the basisprofiel
    handelsnamen: Sequence[Handelsnaam] | UnsetType = UNSET
    adressen: Sequence[Adres] | UnsetType = UNSET
    websites: Sequence[str] | UnsetType = UNSET
    sbi_activiteiten: Sequence[SBIActiviteit] | UnsetType = UNSET
    links: Links | UnsetType = UNSET


#
# Errors
#


class Fout(KvKStruct):
    code: str | UnsetType = UNSET
    omschrijving: str | UnsetType = UNSET


class ErrorResponseBody(KvKStruct):
    """
    Error body for 4xx/5xx responses.
    """

    fout: Sequence[Fout] | UnsetType = UNSET


class KvKResource(BaseResource["KvKClient"]):
    """
    Base resource for all KvK APIs - they share the same error response shape.

    Note that a 401 has an empty body, which results in ``exc.body`` being ``None``.
    """

    # DISCUSSION: a first sketch of declaring the error responses, this needs
    # a more fleshed out example. See ``maykin_api_clients/core/errors.py``.
    errors: ClassVar[ErrorMap] = {"default": ErrorResponseBody}
