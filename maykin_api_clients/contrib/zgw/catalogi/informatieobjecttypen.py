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
from ..typing import URL, Vertrouwelijkheidaanduiding
from .typing import ConceptStatus

#
# Nested resource structs
#


class InformatieObjectTypeOmschrijvingGeneriek(ZGWSchemaStruct):
    informatieobjecttype_omschrijving_generiek: str
    definitie_informatieobjecttype_omschrijving_generiek: str
    herkomst_informatieobjecttype_omschrijving_generiek: str
    hierarchie_informatieobjecttype_omschrijving_generiek: str
    opmerking_informatieobjecttype_omschrijving_generiek: str = ""


#
# Structs
#


class InformatieObjectType(ZGWSchemaStruct):
    url: URL
    catalogus: URL
    omschrijving: str
    vertrouwelijkheidaanduiding: Vertrouwelijkheidaanduiding
    begin_geldigheid: date
    einde_geldigheid: date | None = None
    concept: bool
    besluittypen: Sequence[URL]
    informatieobjectcategorie: str
    trefwoord: Sequence[str] = ()
    omschrijving_generiek: InformatieObjectTypeOmschrijvingGeneriek | None = None
    zaaktypen: Sequence[URL]
    begin_object: date | None
    einde_object: date | None


class InformatieObjectTypeCreate(ZGWSchemaStruct):
    catalogus: URL
    omschrijving: str
    vertrouwelijkheidaanduiding: Vertrouwelijkheidaanduiding
    begin_geldigheid: date
    informatieobjectcategorie: str
    einde_geldigheid: date | None | UnsetType = UNSET
    trefwoord: Sequence[str] | UnsetType = UNSET
    omschrijving_generiek: InformatieObjectTypeOmschrijvingGeneriek | UnsetType = UNSET


#
# Resource
#


class InformatieObjectTypeParams(PaginationParams):
    catalogus: str | UnsetType = UNSET
    datum_geldigheid: date | UnsetType = UNSET
    omschrijving: str | UnsetType = UNSET
    status: ConceptStatus | UnsetType = UNSET
    zaaktype: str | UnsetType = UNSET


class InformatieObjectTypeResource(BaseResource):
    @operation("informatieobjecttypen")
    def list(self, _url_path: str, *, params: InformatieObjectTypeParams | None = None):
        """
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
        New document types are concepts and must be published before the case type.
        """
        return (
            self.http_client.post(_url_path, json=as_json(payload)),
            InformatieObjectType,
        )

    @operation("informatieobjecttypen/{uuid}/publish")
    def publish(self, _url_path: str, *, uuid: UUID):
        return self.http_client.post(_url_path), InformatieObjectType
