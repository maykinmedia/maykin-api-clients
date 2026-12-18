from collections.abc import Sequence
from datetime import date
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
from ..typing import URL, Vertrouwelijkheidaanduiding
from .typing import ConceptStatus

#
# Nested resource structs
#


class InformatieObjectTypeOmschrijvingGeneriek(ZGWSchemaStruct):
    informatieobjecttype_omschrijving_generiek: Annotated[
        str, msgspec.Meta(max_length=80)
    ]
    definitie_informatieobjecttype_omschrijving_generiek: Annotated[
        str, msgspec.Meta(max_length=255)
    ]
    herkomst_informatieobjecttype_omschrijving_generiek: Annotated[
        str, msgspec.Meta(max_length=12)
    ]
    hierarchie_informatieobjecttype_omschrijving_generiek: Annotated[
        str, msgspec.Meta(max_length=80)
    ]
    opmerking_informatieobjecttype_omschrijving_generiek: (
        Annotated[str, msgspec.Meta(max_length=255)] | None
    ) = None


#
# Structs
#


class InformatieObjectType(ZGWSchemaStruct):
    url: URL
    catalogus: URL
    omschrijving: Annotated[str, msgspec.Meta(max_length=80)]
    vertrouwelijkheidaanduiding: Vertrouwelijkheidaanduiding
    begin_geldigheid: date
    einde_geldigheid: date | None = None
    concept: bool
    besluittypen: Sequence[URL]
    informatieobjectcategorie: Annotated[str, msgspec.Meta(max_length=80)]
    trefwoord: Sequence[Annotated[str, msgspec.Meta(max_length=30)]] = ()
    omschrijving_generiek: InformatieObjectTypeOmschrijvingGeneriek
    zaaktypen: Sequence[URL]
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


class InformatieObjectTypeCreate(ZGWSchemaStruct):
    catalogus: URL
    omschrijving: Annotated[str, msgspec.Meta(max_length=80)]
    vertrouwelijkheidaanduiding: Vertrouwelijkheidaanduiding
    begin_geldigheid: date
    informatieobjectcategorie: Annotated[str, msgspec.Meta(max_length=80)]
    einde_geldigheid: date | None | UnsetType = UNSET
    trefwoord: Sequence[Annotated[str, msgspec.Meta(max_length=30)]] | UnsetType = UNSET
    omschrijving_generiek: InformatieObjectTypeOmschrijvingGeneriek | UnsetType = UNSET


#
# Resource
#


class InformatieObjectTypeParams(PaginationParams):
    catalogus: URL | UnsetType = UNSET
    datum_geldigheid: date | UnsetType = UNSET
    omschrijving: str | UnsetType = UNSET
    status: ConceptStatus | UnsetType = UNSET
    zaaktype: URL | UnsetType = UNSET


class InformatieObjectTypeResource(BaseResource):
    @operation("informatieobjecttypen")
    def list(self, _url_path: str, *, params: InformatieObjectTypeParams | None = None):
        """
        Look up a collection of "informatieobjecttypen" (document types).

        Concept document types are left out unless you filter on ``status``.
        """
        return (
            self.http_client.get(_url_path, params=as_params(params)),
            PaginatedResponseBody[InformatieObjectType],
        )

    @operation("informatieobjecttypen/{uuid}")
    def retrieve(self, _url_path: str, *, uuid: UUID):
        return self.http_client.get(_url_path), InformatieObjectType

    @operation("informatieobjecttypen")
    def create(self, _url_path: str, *, payload: InformatieObjectTypeCreate):
        """
        Create an "informatieobjecttype" (document type).

        New document types are concepts and must be published before the case type.
        """
        return (
            self.http_client.post(_url_path, json=as_json(payload)),
            InformatieObjectType,
        )

    @operation("informatieobjecttypen/{uuid}/publish")
    def publish(self, _url_path: str, *, uuid: UUID):
        return self.http_client.post(_url_path), InformatieObjectType
