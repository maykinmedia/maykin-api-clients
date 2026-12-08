from collections.abc import Mapping
from typing import Annotated, Literal
from uuid import UUID

import msgspec
from typing_extensions import TypedDict

from maykin_api_clients.core import UNSET, BaseSchemaStruct, UnsetType

from ..typing import JSONPath


class ApiOrFormMapping(TypedDict, extra_items=Mapping[str, JSONPath]):
    static: Mapping[str, str]


class BaseActie(BaseSchemaStruct):
    uuid: UUID
    # See https://github.com/maykinmedia/open-product/issues/415 for this weird
    # non-polymorphic thing
    type: Literal["dmn", "api", "formulier"]
    naam: Annotated[str, msgspec.Meta(max_length=255)]
    # either DMN table URL, API or form URL. Unknown what the shape is supposed to be
    url: str
    # should be DMNMapping | ApiOrFormMapping | None = None, but msgspec does not
    # support TypedDict unions
    mapping: msgspec.Raw | None
    method: Literal["", "post", "get"] | UnsetType = UNSET


class Actie(BaseActie):
    producttype_uuid: UUID
