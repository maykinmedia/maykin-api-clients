from collections.abc import Sequence
from datetime import date
from typing import Annotated
from uuid import UUID

import msgspec
from dateutil.relativedelta import relativedelta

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
    itemnaam: Annotated[str, msgspec.Meta(max_length=30)]
    vraagstelling: Annotated[str, msgspec.Meta(max_length=255)]
    toelichting: Annotated[str, msgspec.Meta(max_length=1000)] | None = None
    verplicht: bool = False


#
# Structs
#


class StatusType(ZGWSchemaStruct):
    url: URL
    omschrijving: Annotated[str, msgspec.Meta(max_length=80)]
    omschrijving_generiek: Annotated[str, msgspec.Meta(max_length=80)] = ""
    statustekst: Annotated[str, msgspec.Meta(max_length=1000)] = ""
    zaaktype: URL
    zaaktype_identificatie: str
    volgnummer: Annotated[int, msgspec.Meta(ge=1, le=9999)]
    is_eindstatus: bool
    informeren: bool = False
    doorlooptijd: relativedelta | None = None  # ISO 8601 duration
    toelichting: Annotated[str, msgspec.Meta(max_length=1000)] | None = None
    checklistitem_statustype: Sequence[CheckListItem] = ()
    catalogus: URL
    eigenschappen: Sequence[URL]
    zaakobjecttypen: Sequence[URL] = ()
    begin_geldigheid: date | None = None
    """
    Deprecated in the Catalogi API 1.4.0.
    """
    einde_geldigheid: date | None = None
    """
    Deprecated in the Catalogi API 1.4.0.
    """
    begin_object: date | None
    """
    Date of the first version of this object. Deprecated in the Catalogi API 1.4.0.
    """
    einde_object: date | None
    """
    Date of the last version of this object. Deprecated in the Catalogi API 1.4.0.
    """

    @property
    def uuid(self) -> UUID:
        # TODO: use retrieve operation endpoint matching for a nicer implementation,
        # but that requires core changes (see #36)
        return UUID(self.url.rsplit("/", 1)[-1])


class StatusTypeCreate(ZGWSchemaStruct):
    zaaktype: URL
    omschrijving: Annotated[str, msgspec.Meta(max_length=80)]
    volgnummer: Annotated[int, msgspec.Meta(ge=1, le=9999)]
    omschrijving_generiek: Annotated[str, msgspec.Meta(max_length=80)] | UnsetType = (
        UNSET
    )
    statustekst: Annotated[str, msgspec.Meta(max_length=1000)] | UnsetType = UNSET
    informeren: bool | UnsetType = UNSET
    doorlooptijd: relativedelta | None | UnsetType = UNSET  # ISO 8601 duration
    toelichting: Annotated[str, msgspec.Meta(max_length=1000)] | None | UnsetType = (
        UNSET
    )
    checklistitem_statustype: Sequence[CheckListItem] | UnsetType = UNSET
    eigenschappen: Sequence[URL] | UnsetType = UNSET
    begin_geldigheid: date | None | UnsetType = UNSET
    """
    Deprecated in the Catalogi API 1.4.0.
    """
    einde_geldigheid: date | None | UnsetType = UNSET
    """
    Deprecated in the Catalogi API 1.4.0.
    """


#
# Resource
#


class StatusTypeParams(PaginationParams):
    datum_geldigheid: date | UnsetType = UNSET
    status: ConceptStatus | UnsetType = UNSET
    zaaktype: URL | UnsetType = UNSET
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
        Create a "statustype" (status type) for a case type.

        The status type with the highest ``volgnummer`` of a case type is its final
        status (``is_eindstatus``).
        """
        return self.http_client.post(_url_path, json=as_json(payload)), StatusType
