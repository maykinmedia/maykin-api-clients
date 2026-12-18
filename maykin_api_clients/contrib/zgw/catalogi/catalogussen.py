from collections.abc import Sequence
from datetime import date
from typing import Annotated
from uuid import UUID

import msgspec

from maykin_api_clients.core import (
    UNSET,
    BaseResource,
    UnsetType,
    as_json,
    as_params,
    operation,
)

from ..common import PaginatedResponseBody, PaginationParams, ZGWSchemaStruct
from ..typing import URL

#
# Structs
#


class Catalogus(ZGWSchemaStruct):
    url: URL
    domein: Annotated[str, msgspec.Meta(max_length=5)]
    rsin: Annotated[str, msgspec.Meta(max_length=9)]
    contactpersoon_beheer_naam: Annotated[str, msgspec.Meta(max_length=40)]
    contactpersoon_beheer_telefoonnummer: Annotated[
        str, msgspec.Meta(max_length=20)
    ] = ""
    contactpersoon_beheer_emailadres: Annotated[str, msgspec.Meta(max_length=254)] = ""
    zaaktypen: Sequence[URL]
    besluittypen: Sequence[URL]
    informatieobjecttypen: Sequence[URL]
    naam: Annotated[str, msgspec.Meta(max_length=200)] | None = None
    versie: Annotated[str, msgspec.Meta(max_length=20)] | None = None
    begindatum_versie: date | None = None

    @property
    def uuid(self) -> UUID:
        # TODO: use retrieve operation endpoint matching for a nicer implementation,
        # but that requires core changes (see #36)
        return UUID(self.url.rsplit("/", 1)[-1])


class CatalogusCreate(ZGWSchemaStruct):
    domein: Annotated[str, msgspec.Meta(max_length=5)]
    rsin: Annotated[str, msgspec.Meta(max_length=9)]
    contactpersoon_beheer_naam: Annotated[str, msgspec.Meta(max_length=40)]
    contactpersoon_beheer_telefoonnummer: (
        Annotated[str, msgspec.Meta(max_length=20)] | UnsetType
    ) = UNSET
    contactpersoon_beheer_emailadres: (
        Annotated[str, msgspec.Meta(max_length=254)] | UnsetType
    ) = UNSET
    naam: Annotated[str, msgspec.Meta(max_length=200)] | None | UnsetType = UNSET
    versie: Annotated[str, msgspec.Meta(max_length=20)] | None | UnsetType = UNSET
    begindatum_versie: date | None | UnsetType = UNSET


#
# Resource
#


class CatalogusParams(PaginationParams):
    domein: str | UnsetType = UNSET
    rsin: str | UnsetType = UNSET


class CatalogusResource(BaseResource):
    @operation("catalogussen")
    def list(self, _url_path: str, *, params: CatalogusParams | None = None):
        return (
            self.http_client.get(_url_path, params=as_params(params)),
            PaginatedResponseBody[Catalogus],
        )

    @operation("catalogussen/{uuid}")
    def retrieve(self, _url_path: str, *, uuid: UUID):
        return self.http_client.get(_url_path), Catalogus

    @operation("catalogussen")
    def create(self, _url_path: str, *, payload: CatalogusCreate):
        return self.http_client.post(_url_path, json=as_json(payload)), Catalogus
