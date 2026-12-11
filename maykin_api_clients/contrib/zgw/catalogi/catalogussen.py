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


class Catalogus(ZGWSchemaStruct):
    url: str
    domein: str
    rsin: str
    contactpersoon_beheer_naam: str
    contactpersoon_beheer_telefoonnummer: str = ""
    contactpersoon_beheer_emailadres: str = ""
    zaaktypen: Sequence[str]
    besluittypen: Sequence[str]
    informatieobjecttypen: Sequence[str]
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


CATALOGUS_LIST = "catalogussen"
CATALOGUS_DETAIL = "catalogussen/{uuid}"


class CatalogusParams(PaginationParams):
    domein: str | UnsetType = UNSET
    rsin: str | UnsetType = UNSET


class CatalogusResource(BaseResource):
    @operation(CATALOGUS_LIST)
    def list(self, _url_path: str, *, params: CatalogusParams | None = None):
        return (
            self.http_client.get(_url_path, params=as_params(params)),
            PaginatedResponseBody[Catalogus],
        )

    @operation(CATALOGUS_DETAIL)
    def retrieve(self, _url_path: str, *, uuid: UUID):
        return self.http_client.get(_url_path), Catalogus

    @operation(CATALOGUS_LIST)
    def create(self, _url_path: str, *, payload: CatalogusCreate):
        return self.http_client.post(_url_path, json=as_json(payload)), Catalogus
