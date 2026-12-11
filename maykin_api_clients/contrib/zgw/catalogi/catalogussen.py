from collections.abc import Sequence
from datetime import date
from uuid import UUID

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
    domein: str
    rsin: str
    contactpersoon_beheer_naam: str
    contactpersoon_beheer_telefoonnummer: str = ""
    contactpersoon_beheer_emailadres: str = ""
    zaaktypen: Sequence[URL]
    besluittypen: Sequence[URL]
    informatieobjecttypen: Sequence[URL]
    naam: str = ""
    versie: str = ""
    begindatum_versie: date | None = None


class CatalogusCreate(ZGWSchemaStruct):
    domein: str
    rsin: str
    contactpersoon_beheer_naam: str
    contactpersoon_beheer_telefoonnummer: str | UnsetType = UNSET
    contactpersoon_beheer_emailadres: str | UnsetType = UNSET
    naam: str | UnsetType = UNSET
    versie: str | UnsetType = UNSET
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
