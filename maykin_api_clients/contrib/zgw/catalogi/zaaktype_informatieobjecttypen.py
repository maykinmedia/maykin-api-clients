from typing import Literal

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
    url: str
    zaaktype: str
    zaaktype_identificatie: str
    informatieobjecttype: str
    volgnummer: int
    richting: Richting
    statustype: str | None = None
    catalogus: str


class ZaakTypeInformatieObjectTypeCreate(ZGWSchemaStruct):
    zaaktype: URL
    informatieobjecttype: URL
    volgnummer: int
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
