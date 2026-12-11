from collections.abc import Sequence
from datetime import date
from typing import Annotated, Literal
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

type IndicatieInternOfExtern = Literal["intern", "extern"]

#
# Nested resource structs
#


class ReferentieProces(ZGWSchemaStruct):
    naam: Annotated[str, msgspec.Meta(max_length=80)]
    link: Annotated[str, msgspec.Meta(max_length=200)] = ""


class ZaakTypenRelatie(ZGWSchemaStruct):
    zaaktype: Annotated[str, msgspec.Meta(max_length=200)]
    aard_relatie: Literal["vervolg", "bijdrage", "onderwerp"]
    toelichting: Annotated[str, msgspec.Meta(max_length=255)] = ""


class BronCatalogus(ZGWSchemaStruct):
    url: Annotated[str, msgspec.Meta(max_length=200)]
    """
    ``""`` when the case type was not imported from another catalogue.
    """
    domein: Annotated[str, msgspec.Meta(max_length=5)]
    rsin: Annotated[str, msgspec.Meta(max_length=9)]
    """
    The spec requires 9 characters, but Open Zaak returns ``""`` when the case type
    was not imported from another catalogue.
    """


class BronZaakType(ZGWSchemaStruct):
    url: Annotated[str, msgspec.Meta(max_length=200)]
    """
    ``""`` when the case type was not imported from another catalogue.
    """
    identificatie: Annotated[str, msgspec.Meta(max_length=50)]
    omschrijving: Annotated[str, msgspec.Meta(max_length=80)]


#
# Structs
#


class ZaakType(ZGWSchemaStruct):
    url: URL
    identificatie: Annotated[str, msgspec.Meta(max_length=50)] = ""
    omschrijving: Annotated[str, msgspec.Meta(max_length=80)]
    omschrijving_generiek: Annotated[str, msgspec.Meta(max_length=80)] = ""
    vertrouwelijkheidaanduiding: Vertrouwelijkheidaanduiding
    doel: str
    aanleiding: str
    toelichting: str = ""
    indicatie_intern_of_extern: IndicatieInternOfExtern
    handeling_initiator: Annotated[str, msgspec.Meta(max_length=20)]
    onderwerp: Annotated[str, msgspec.Meta(max_length=80)]
    handeling_behandelaar: Annotated[str, msgspec.Meta(max_length=20)]
    doorlooptijd: str  # ISO 8601 duration, see #35
    servicenorm: str | None = None  # ISO 8601 duration, see #35
    opschorting_en_aanhouding_mogelijk: bool
    verlenging_mogelijk: bool
    verlengingstermijn: str | None = None  # ISO 8601 duration, see #35
    trefwoorden: Sequence[Annotated[str, msgspec.Meta(max_length=30)]] = ()
    publicatie_indicatie: bool
    publicatietekst: str = ""
    verantwoordingsrelatie: Sequence[Annotated[str, msgspec.Meta(max_length=40)]] = ()
    producten_of_diensten: Sequence[URL]
    selectielijst_procestype: Annotated[str, msgspec.Meta(max_length=200)] = ""
    referentieproces: ReferentieProces
    concept: bool
    verantwoordelijke: Annotated[str, msgspec.Meta(max_length=50)]
    broncatalogus: BronCatalogus | None = None
    bronzaaktype: BronZaakType | None = None
    begin_geldigheid: date
    einde_geldigheid: date | None = None
    versiedatum: date
    begin_object: date | None
    einde_object: date | None
    catalogus: URL
    statustypen: Sequence[URL]
    resultaattypen: Sequence[URL]
    eigenschappen: Sequence[URL]
    informatieobjecttypen: Sequence[URL]
    roltypen: Sequence[URL]
    besluittypen: Sequence[URL]
    deelzaaktypen: Sequence[URL] = ()
    gerelateerde_zaaktypen: Sequence[ZaakTypenRelatie]
    zaakobjecttypen: Sequence[URL]


class ZaakTypeCreate(ZGWSchemaStruct):
    catalogus: URL
    omschrijving: Annotated[str, msgspec.Meta(max_length=80)]
    vertrouwelijkheidaanduiding: Vertrouwelijkheidaanduiding
    doel: str
    aanleiding: str
    indicatie_intern_of_extern: IndicatieInternOfExtern
    handeling_initiator: Annotated[str, msgspec.Meta(max_length=20)]
    onderwerp: Annotated[str, msgspec.Meta(max_length=80)]
    handeling_behandelaar: Annotated[str, msgspec.Meta(max_length=20)]
    doorlooptijd: str  # ISO 8601 duration, see #35
    opschorting_en_aanhouding_mogelijk: bool
    verlenging_mogelijk: bool
    publicatie_indicatie: bool
    referentieproces: ReferentieProces
    verantwoordelijke: Annotated[str, msgspec.Meta(max_length=50)]
    begin_geldigheid: date
    versiedatum: date
    producten_of_diensten: Sequence[URL] = msgspec.field(default_factory=list)
    besluittypen: Sequence[URL] = msgspec.field(default_factory=list)
    gerelateerde_zaaktypen: Sequence[ZaakTypenRelatie] = msgspec.field(
        default_factory=list
    )
    identificatie: Annotated[str, msgspec.Meta(max_length=50)] | UnsetType = UNSET
    omschrijving_generiek: Annotated[str, msgspec.Meta(max_length=80)] | UnsetType = (
        UNSET
    )
    toelichting: str | UnsetType = UNSET
    servicenorm: str | None | UnsetType = UNSET  # ISO 8601 duration, see #35
    verlengingstermijn: str | None | UnsetType = UNSET  # ISO 8601 duration, see #35
    trefwoorden: Sequence[Annotated[str, msgspec.Meta(max_length=30)]] | UnsetType = (
        UNSET
    )
    publicatietekst: str | UnsetType = UNSET
    verantwoordingsrelatie: (
        Sequence[Annotated[str, msgspec.Meta(max_length=40)]] | UnsetType
    ) = UNSET
    selectielijst_procestype: (
        Annotated[str, msgspec.Meta(max_length=200)] | UnsetType
    ) = UNSET
    einde_geldigheid: date | None | UnsetType = UNSET
    deelzaaktypen: Sequence[URL] | UnsetType = UNSET


#
# Resource
#


class ZaakTypeParams(PaginationParams):
    catalogus: str | UnsetType = UNSET
    datum_geldigheid: date | UnsetType = UNSET
    identificatie: str | UnsetType = UNSET
    status: ConceptStatus | UnsetType = UNSET
    trefwoorden: str | UnsetType = UNSET


class ZaakTypeResource(BaseResource):
    @operation("zaaktypen")
    def list(self, _url_path: str, *, params: ZaakTypeParams | None = None):
        """
        Concept case types are left out unless you filter on ``status``.
        """
        return (
            self.http_client.get(_url_path, params=as_params(params)),
            PaginatedResponseBody[ZaakType],
        )

    @operation("zaaktypen/{uuid}")
    def retrieve(self, _url_path: str, *, uuid: UUID):
        return self.http_client.get(_url_path), ZaakType

    @operation("zaaktypen")
    def create(self, _url_path: str, *, payload: ZaakTypeCreate):
        """
        New case types are concepts. Publish them before creating cases.
        """
        return self.http_client.post(_url_path, json=as_json(payload)), ZaakType

    @operation("zaaktypen/{uuid}/publish")
    def publish(self, _url_path: str, *, uuid: UUID):
        """
        Open Zaak only publishes a case type with at least two status types, a result
        type, a role type, and published document types.
        """
        return self.http_client.post(_url_path), ZaakType
