"""
Shared schema components of the BRP API Personen.
"""

from collections.abc import Sequence
from datetime import date
from typing import TYPE_CHECKING, ClassVar

from maykin_api_clients.core import (
    UNSET,
    BaseResource,
    BaseSchemaStruct,
    ErrorMap,
    UnsetType,
)

if TYPE_CHECKING:
    # resolves the "BRPClient" forward reference in BRPResource for type checkers
    from .client import BRPClient  # noqa: F401


class BRPStruct(BaseSchemaStruct, rename="camel"):
    """
    Base struct for BRP schemas - the API uses camelCase attribute names.
    """


class Waardetabel(BRPStruct):
    """
    A value from one of the national reference tables (landelijke tabellen).
    """

    code: str | UnsetType = UNSET
    omschrijving: str | UnsetType = UNSET


#
# Dates
#
# The spec models (partially) unknown dates as a tagged union on ``type`` - so unlike
# the KvK date strings, these decode straight into Python types.
#


class AbstractDatum(BRPStruct, tag_field="type"):
    lang_formaat: str
    """
    The date written out in Dutch, e.g. ``"26 mei 1983"``.
    """


class VolledigeDatum(AbstractDatum, tag="Datum"):
    datum: date


class DatumOnbekend(AbstractDatum, tag="DatumOnbekend"):
    onbekend: bool = True


class JaarDatum(AbstractDatum, tag="JaarDatum"):
    """
    A date of which the month and day are unknown.
    """

    jaar: int


class JaarMaandDatum(AbstractDatum, tag="JaarMaandDatum"):
    """
    A date of which the day is unknown.
    """

    jaar: int
    maand: int


# NOTE: deliberately plain assignments rather than ``type`` statements for the unions -
# msgspec handles TypeAliasType differently (see UnsetType in
# maykin_api_clients.core.structs).
Datum = VolledigeDatum | DatumOnbekend | JaarDatum | JaarMaandDatum


class InOnderzoek(BRPStruct):
    """
    Base for the indications of which data is being investigated (in onderzoek).
    """

    datum_ingang_onderzoek: Datum | UnsetType = UNSET


#
# Errors
#


class Foutbericht(BRPStruct):
    """
    Error body (RFC 7807 problem details).
    """

    type: str | UnsetType = UNSET  # uri
    title: str | UnsetType = UNSET
    status: int | UnsetType = UNSET
    detail: str | UnsetType = UNSET
    instance: str | UnsetType = UNSET  # uri
    code: str | UnsetType = UNSET


class InvalidParam(BRPStruct):
    type: str | UnsetType = UNSET  # uri
    name: str | UnsetType = UNSET
    code: str | UnsetType = UNSET
    reason: str | UnsetType = UNSET


class BadRequestFoutbericht(Foutbericht):
    invalid_params: Sequence[InvalidParam] | UnsetType = UNSET


class BRPResource(BaseResource["BRPClient"]):
    """
    Base resource for the BRP API.
    """

    errors: ClassVar[ErrorMap] = {
        400: BadRequestFoutbericht,
        "default": Foutbericht,
    }
