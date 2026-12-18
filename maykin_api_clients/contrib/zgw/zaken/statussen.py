from collections.abc import Sequence
from datetime import datetime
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


class Status(ZGWSchemaStruct):
    url: URL
    uuid: UUID
    zaak: URL
    statustype: URL
    datum_status_gezet: datetime
    statustoelichting: Annotated[str, msgspec.Meta(max_length=1000)] = ""
    indicatie_laatst_gezette_status: bool
    gezetdoor: URL | None = None
    """
    URL of the role that set the status.
    """
    zaakinformatieobjecten: Sequence[URL]


class StatusCreate(ZGWSchemaStruct):
    zaak: URL
    statustype: URL
    datum_status_gezet: datetime
    statustoelichting: Annotated[str, msgspec.Meta(max_length=1000)] | UnsetType = UNSET
    gezetdoor: URL | None | UnsetType = UNSET
    """
    URL of the role that set the status.
    """


#
# Resource
#


class StatusParams(PaginationParams):
    zaak: URL | UnsetType = UNSET
    statustype: URL | UnsetType = UNSET
    indicatie_laatst_gezette_status: bool | UnsetType = UNSET


class StatusResource(BaseResource):
    @operation("statussen")
    def list(self, _url_path: str, *, params: StatusParams | None = None):
        return (
            self.http_client.get(_url_path, params=as_params(params)),
            PaginatedResponseBody[Status],
        )

    @operation("statussen/{uuid}")
    def retrieve(self, _url_path: str, *, uuid: UUID):
        return self.http_client.get(_url_path), Status

    @operation("statussen")
    def create(self, _url_path: str, *, payload: StatusCreate):
        """
        Set a status on a "zaak" (case).

        Setting the final status closes the case, which needs a result first.
        """
        return self.http_client.post(_url_path, json=as_json(payload)), Status
