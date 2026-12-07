from collections.abc import Sequence
from datetime import date, datetime
from uuid import UUID

from maykin_api_clients.core import (
    UNSET,
    BaseResource,
    BaseSchemaStruct,
    UnsetType,
    as_params,
    operation,
)

from ..common import PaginatedResponseBody, PaginationParams
from ..typing import ProductTypeAllowedStates

#
# Structs
#


class NestedProductType(BaseSchemaStruct):
    uuid: UUID
    code: str
    naam: str
    uniforme_product_naam: str | None  # the API spec lies
    toegestane_statussen: Sequence[ProductTypeAllowedStates] | None = None
    gepubliceerd: bool
    aanmaak_datum: datetime
    update_datum: datetime
    taal: str
    keywords: Sequence[str] | None = None
    publicatie_start_datum: date | None = None
    publicatie_eind_datum: date | None = None


class BaseThema(BaseSchemaStruct):
    uuid: UUID
    naam: str
    beschrijving: str | UnsetType = UNSET
    gepubliceerd: bool | UnsetType = UNSET
    aanmaak_datum: datetime
    update_datum: datetime
    hoofd_thema: str | None


class Thema(BaseThema):
    producttypen: Sequence[NestedProductType]


#
# Resources
#


class ThemaParams(PaginationParams):
    # these are some of the available query parameters, append when/if needed
    aanmaak_datum: datetime | UnsetType = UNSET
    gepubliceerd: bool | UnsetType = UNSET
    naam: str | UnsetType = UNSET
    producttypen__uuid: str | UUID | UnsetType = UNSET
    update_datum: datetime | UnsetType = UNSET


class ThemaResource(BaseResource):
    @operation("producttypen/api/v1/themas")
    def list(self, _url_path: str, *, params: ThemaParams | None = None):
        return (
            self.http_client.get(_url_path, params=as_params(params)),
            PaginatedResponseBody[Thema],
        )
