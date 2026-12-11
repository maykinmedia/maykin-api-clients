from typing import Annotated, Literal

import msgspec

from maykin_api_clients.core import (
    UNSET,
    BaseResource,
    UnsetType,
    as_json,
    operation,
)

from ..common import ZGWSchemaStruct
from ..typing import URL

type Richting = Literal["inkomend", "intern", "uitgaand"]

#
# Structs
#


class ZaakTypeInformatieObjectType(ZGWSchemaStruct):
    url: URL
    zaaktype: URL
    zaaktype_identificatie: str
    informatieobjecttype: URL
    volgnummer: Annotated[int, msgspec.Meta(ge=1, le=999)]
    richting: Richting
    statustype: URL | None = None
    catalogus: URL


class ZaakTypeInformatieObjectTypeCreate(ZGWSchemaStruct):
    zaaktype: URL
    informatieobjecttype: URL
    volgnummer: Annotated[int, msgspec.Meta(ge=1, le=999)]
    richting: Richting
    statustype: URL | None | UnsetType = UNSET


#
# Resource
#


class ZaakTypeInformatieObjectTypeResource(BaseResource):
    @operation("zaaktype-informatieobjecttypen")
    def create(self, _url_path: str, *, payload: ZaakTypeInformatieObjectTypeCreate):
        """
        Both the case type and the document type must be in the same catalogus.
        """
        return (
            self.http_client.post(_url_path, json=as_json(payload)),
            ZaakTypeInformatieObjectType,
        )
