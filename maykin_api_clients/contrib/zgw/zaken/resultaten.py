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
from ..utils import _extract_uuid_from_detail_resource_url

#
# Structs
#


class Resultaat(ZGWSchemaStruct):
    url: URL
    uuid: UUID
    zaak: URL
    resultaattype: URL
    toelichting: Annotated[str, msgspec.Meta(max_length=1000)] = ""

    @property
    def resultaattype_uuid(self) -> UUID:
        return _extract_uuid_from_detail_resource_url(self.resultaattype)


class ResultaatCreate(ZGWSchemaStruct):
    zaak: URL
    resultaattype: URL
    toelichting: Annotated[str, msgspec.Meta(max_length=1000)] | UnsetType = UNSET


#
# Resource
#


class ResultaatParams(PaginationParams):
    zaak: URL | UnsetType = UNSET
    resultaattype: URL | UnsetType = UNSET


class ResultaatResource(BaseResource):
    @operation("resultaten")
    def list(self, _url_path: str, *, params: ResultaatParams | None = None):
        return (
            self.http_client.get(_url_path, params=as_params(params)),
            PaginatedResponseBody[Resultaat],
        )

    @operation("resultaten/{uuid}")
    def retrieve(self, _url_path: str, *, uuid: UUID):
        return self.http_client.get(_url_path), Resultaat

    @operation("resultaten")
    def create(self, _url_path: str, *, payload: ResultaatCreate):
        """
        Set a Resultaat on a "zaak" (case).

        Setting the final Resultaat closes the case, which needs a result first.
        """
        return self.http_client.post(_url_path, json=as_json(payload)), Resultaat
