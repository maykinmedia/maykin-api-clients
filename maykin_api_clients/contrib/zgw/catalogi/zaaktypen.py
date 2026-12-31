from collections.abc import Sequence
from datetime import date
from typing import Annotated, Literal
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
from ..typing import URL, URLOrEmpty, Vertrouwelijkheidaanduiding
from .typing import ConceptStatus

type IndicatieInternOfExtern = Literal["intern", "extern"]

#
# Nested resource structs
#


class ReferentieProces(ZGWSchemaStruct):
    naam: Annotated[str, msgspec.Meta(max_length=80)]
    link: URLOrEmpty = ""


class ZaakTypenRelatie(ZGWSchemaStruct):
    zaaktype: URLOrEmpty
    aard_relatie: Literal["vervolg", "bijdrage", "onderwerp"]
    toelichting: Annotated[str, msgspec.Meta(max_length=255)] = ""


class BronCatalogus(ZGWSchemaStruct):
    url: URLOrEmpty
    domein: Annotated[str, msgspec.Meta(max_length=5)]
    rsin: Annotated[str, msgspec.Meta(max_length=9)]


class BronZaakType(ZGWSchemaStruct):
    url: URLOrEmpty
    identificatie: Annotated[str, msgspec.Meta(max_length=50)]
    omschrijving: Annotated[str, msgspec.Meta(max_length=80)]


#
# Structs
#


class ZaakType(ZGWSchemaStruct):
    url: URL
    identificatie: Annotated[str, msgspec.Meta(max_length=50)]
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
    doorlooptijd: relativedelta  # ISO 8601 duration
    servicenorm: relativedelta | None = None  # ISO 8601 duration
    opschorting_en_aanhouding_mogelijk: bool
    verlenging_mogelijk: bool
    verlengingstermijn: relativedelta | None = None  # ISO 8601 duration
    trefwoorden: Sequence[Annotated[str, msgspec.Meta(max_length=30)]] = ()
    publicatie_indicatie: bool
    publicatietekst: str = ""
    verantwoordingsrelatie: Sequence[Annotated[str, msgspec.Meta(max_length=40)]] = ()
    producten_of_diensten: Sequence[URL]
    selectielijst_procestype: URLOrEmpty = ""
    referentieproces: ReferentieProces
    concept: bool
    verantwoordelijke: Annotated[str, msgspec.Meta(max_length=50)]
    broncatalogus: BronCatalogus
    bronzaaktype: BronZaakType
    begin_geldigheid: date
    einde_geldigheid: date | None = None
    versiedatum: date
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
    catalogus: URL
    statustypen: Sequence[URL]
    resultaattypen: Sequence[URL]
    eigenschappen: Sequence[URL]
    informatieobjecttypen: Sequence[URL]
    roltypen: Sequence[URL]
    besluittypen: Sequence[URL]
    deelzaaktypen: Sequence[URL]
    gerelateerde_zaaktypen: Sequence[ZaakTypenRelatie]
    zaakobjecttypen: Sequence[URL]

    @property
    def uuid(self) -> UUID:
        # TODO: use retrieve operation endpoint matching for a nicer implementation,
        # but that requires core changes (see #36)
        return UUID(self.url.rsplit("/", 1)[-1])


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
    doorlooptijd: relativedelta  # ISO 8601 duration
    opschorting_en_aanhouding_mogelijk: bool
    verlenging_mogelijk: bool
    publicatie_indicatie: bool
    referentieproces: ReferentieProces
    verantwoordelijke: Annotated[str, msgspec.Meta(max_length=50)]
    begin_geldigheid: date
    versiedatum: date
    """
    Deprecated in the Catalogi API 1.4.0.
    """
    producten_of_diensten: Sequence[URL]
    besluittypen: Sequence[URL]
    gerelateerde_zaaktypen: Sequence[ZaakTypenRelatie]
    identificatie: Annotated[str, msgspec.Meta(max_length=50)] | UnsetType = UNSET
    omschrijving_generiek: Annotated[str, msgspec.Meta(max_length=80)] | UnsetType = (
        UNSET
    )
    toelichting: str | UnsetType = UNSET
    servicenorm: relativedelta | None | UnsetType = UNSET  # ISO 8601 duration
    verlengingstermijn: relativedelta | None | UnsetType = UNSET  # ISO 8601 duration
    trefwoorden: Sequence[Annotated[str, msgspec.Meta(max_length=30)]] | UnsetType = (
        UNSET
    )
    publicatietekst: str | UnsetType = UNSET
    verantwoordingsrelatie: (
        Sequence[Annotated[str, msgspec.Meta(max_length=40)]] | UnsetType
    ) = UNSET
    selectielijst_procestype: URLOrEmpty | UnsetType = UNSET
    einde_geldigheid: date | None | UnsetType = UNSET
    deelzaaktypen: Sequence[URL] | UnsetType = UNSET
    broncatalogus: BronCatalogus | UnsetType = UNSET
    bronzaaktype: BronZaakType | UnsetType = UNSET


#
# Resource
#


class ZaakTypeParams(PaginationParams):
    catalogus: URL | UnsetType = UNSET
    datum_geldigheid: date | UnsetType = UNSET
    identificatie: str | UnsetType = UNSET
    status: ConceptStatus | UnsetType = UNSET
    trefwoorden: str | UnsetType = UNSET


class ZaakTypeResource(BaseResource):
    @operation("zaaktypen")
    def list(self, _url_path: str, *, params: ZaakTypeParams | None = None):
        """
        Look up a collection of "zaaktypen" (case types).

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
        Create a "zaaktype" (case type).

        New case types are concepts. Publish them before creating cases.
        """
        return self.http_client.post(_url_path, json=as_json(payload)), ZaakType

    @operation("zaaktypen/{uuid}/publish")
    def publish(self, _url_path: str, *, uuid: UUID):
        """
        Publish a concept "zaaktype" (case type).

        Open Zaak only publishes a case type with at least two status types, a result
        type, a role type, and published document types.
        """
        return self.http_client.post(_url_path), ZaakType
