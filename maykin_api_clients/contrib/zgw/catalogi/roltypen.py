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
from ..typing import URL, RolOmschrijvingGeneriek
from .typing import ConceptStatus

#
# Structs
#


class RolType(ZGWSchemaStruct):
    url: str
    zaaktype: str
    zaaktype_identificatie: str
    omschrijving: str
    omschrijving_generiek: RolOmschrijvingGeneriek
    catalogus: str
    begin_geldigheid: date | None = None
    einde_geldigheid: date | None = None
    begin_object: date | None
    einde_object: date | None


class RolTypeCreate(ZGWSchemaStruct):
    zaaktype: URL
    omschrijving: str
    omschrijving_generiek: RolOmschrijvingGeneriek
    begin_geldigheid: date | None | UnsetType = UNSET
    einde_geldigheid: date | None | UnsetType = UNSET


#
# Resource
#


class RolTypeParams(PaginationParams):
    datum_geldigheid: date | UnsetType = UNSET
    omschrijving: str | UnsetType = UNSET
    omschrijving_generiek: RolOmschrijvingGeneriek | UnsetType = UNSET
    status: ConceptStatus | UnsetType = UNSET
    zaaktype: str | UnsetType = UNSET
    zaaktype_identificatie: str | UnsetType = UNSET


class RolTypeResource(BaseResource):
    @operation("roltypen")
    def list(self, _url_path: str, *, params: RolTypeParams | None = None):
        return (
            self.http_client.get(_url_path, params=as_params(params)),
            PaginatedResponseBody[RolType],
        )

    @operation("roltypen/{uuid}")
    def retrieve(self, _url_path: str, *, uuid: UUID):
        return self.http_client.get(_url_path), RolType

    @operation("roltypen")
    def create(self, _url_path: str, *, payload: RolTypeCreate):
        return self.http_client.post(_url_path, json=as_json(payload)), RolType
