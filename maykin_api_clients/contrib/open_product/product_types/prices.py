from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import Annotated
from uuid import UUID

import msgspec

from maykin_api_clients.core import (
    UNSET,
    BaseResource,
    BaseSchemaStruct,
    UnsetType,
    as_params,
    operation,
)

from ..common import PaginatedResponseBody, PaginationParams
from .dmn import DMNMapping

#
# Structs
#


class PrijsOptie(BaseSchemaStruct):
    uuid: UUID | UnsetType = UNSET
    bedrag: Decimal
    beschrijving: Annotated[str, msgspec.Meta(max_length=255)]


class PrijsRegel(BaseSchemaStruct):
    uuid: UUID | UnsetType = UNSET
    url: str  # uri
    beschrijving: Annotated[str, msgspec.Meta(max_length=255)]
    mapping: DMNMapping | None = None


class BasePrijs(BaseSchemaStruct):
    uuid: UUID
    # at runtime, either price options or price rules should be returned
    prijsopties: Sequence[PrijsOptie] | UnsetType = UNSET
    prijsregels: Sequence[PrijsRegel] | UnsetType = UNSET
    actief_vanaf: date


class Prijs(BasePrijs):
    producttype_uuid: UUID


#
# Resource
#


class PrijsParams(PaginationParams):
    # these are some of the available query parameters, append when/if needed
    actief_vanaf: date | UnsetType = UNSET
    actief_vanaf__gte: date | UnsetType = UNSET
    actief_vanaf__lte: date | UnsetType = UNSET
    producttype__uuid: str | UUID | UnsetType = UNSET


class PrijsResource(BaseResource):
    @operation("producttypen/api/v1/prijzen")
    def list(self, _url_path: str, *, params: PrijsParams | None = None):
        return (
            self.http_client.get(_url_path, params=as_params(params)),
            PaginatedResponseBody[Prijs],
        )
