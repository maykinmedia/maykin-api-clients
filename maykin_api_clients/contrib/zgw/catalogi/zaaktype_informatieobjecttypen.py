from typing import Annotated, Literal
from uuid import UUID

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
    """URL of the InformatieObjectType. The VNG Catalogi API (1.3+) defines this as the
    omschrijving (max 100), but Open Zaak still uses a URL, see
    https://github.com/VNG-Realisatie/gemma-zaken/issues/2520 and
    https://github.com/open-zaak/open-zaak/issues/1864."""
    volgnummer: Annotated[int, msgspec.Meta(ge=1, le=999)]
    richting: Richting
    statustype: URL | None = None
    catalogus: URL

    @property
    def uuid(self) -> UUID:
        # TODO: use retrieve operation endpoint matching for a nicer implementation,
        # but that requires core changes (see #36)
        return UUID(self.url.rsplit("/", 1)[-1])


class ZaakTypeInformatieObjectTypeCreate(ZGWSchemaStruct):
    zaaktype: URL
    informatieobjecttype: URL
    """URL of the InformatieObjectType. The VNG Catalogi API (1.3+) defines this as the
    omschrijving (max 100), but Open Zaak still uses a URL, see
    https://github.com/VNG-Realisatie/gemma-zaken/issues/2520 and
    https://github.com/open-zaak/open-zaak/issues/1864."""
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
        Link an "informatieobjecttype" (document type) to a "zaaktype" (case type).

        Both the case type and the document type must be in the same catalogus.
        """
        return (
            self.http_client.post(_url_path, json=as_json(payload)),
            ZaakTypeInformatieObjectType,
        )
