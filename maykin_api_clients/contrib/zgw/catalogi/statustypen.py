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
from .typing import ConceptStatus

#
# Nested resource structs
#


class CheckListItem(ZGWSchemaStruct):
    itemnaam: str
    vraagstelling: str
    toelichting: str = ""
    verplicht: bool = False


#
# Structs
#


class StatusType(ZGWSchemaStruct):
    url: str
    omschrijving: str
    omschrijving_generiek: str = ""
    statustekst: str = ""
    zaaktype: str
    zaaktype_identificatie: str
    volgnummer: int
    is_eindstatus: bool
    informeren: bool = False
    doorlooptijd: str | None = None  # ISO 8601 duration, see #35
    toelichting: str | None = None
    checklistitem_statustype: Sequence[CheckListItem] = ()
    catalogus: str
    eigenschappen: Sequence[str]
    zaakobjecttypen: Sequence[str]
    begin_geldigheid: date | None = None
    einde_geldigheid: date | None = None
    begin_object: date | None
    einde_object: date | None


class StatusTypeCreate(ZGWSchemaStruct):
    zaaktype: URL
    omschrijving: str
    volgnummer: int
    omschrijving_generiek: str | UnsetType = UNSET
    statustekst: str | UnsetType = UNSET
    informeren: bool | UnsetType = UNSET
    doorlooptijd: str | None | UnsetType = UNSET  # ISO 8601 duration, see #35
    toelichting: str | None | UnsetType = UNSET
    checklistitem_statustype: Sequence[CheckListItem] | UnsetType = UNSET
    begin_geldigheid: date | None | UnsetType = UNSET
    einde_geldigheid: date | None | UnsetType = UNSET


#
# Resource
#


class StatusTypeParams(PaginationParams):
    datum_geldigheid: date | UnsetType = UNSET
    status: ConceptStatus | UnsetType = UNSET
    zaaktype: str | UnsetType = UNSET
    zaaktype_identificatie: str | UnsetType = UNSET


class StatusTypeResource(BaseResource):
    @operation("statustypen")
    def list(self, _url_path: str, *, params: StatusTypeParams | None = None):
        return (
            self.http_client.get(_url_path, params=as_params(params)),
            PaginatedResponseBody[StatusType],
        )

    @operation("statustypen/{uuid}")
    def retrieve(self, _url_path: str, *, uuid: UUID):
        return self.http_client.get(_url_path), StatusType

    @operation("statustypen")
    def create(self, _url_path: str, *, payload: StatusTypeCreate):
        """
        The status type with the highest ``volgnummer`` of a case type is its final
        status (``is_eindstatus``).
        """
        return self.http_client.post(_url_path, json=as_json(payload)), StatusType
