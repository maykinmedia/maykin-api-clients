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
from ..typing import URL, Archiefnominatie
from .typing import ConceptStatus

#
# Nested resource structs
#


class BrondatumArchiefprocedure(ZGWSchemaStruct):
    afleidingswijze: Literal[
        "afgehandeld",
        "ander_datumkenmerk",
        "eigenschap",
        "gerelateerde_zaak",
        "hoofdzaak",
        "ingangsdatum_besluit",
        "termijn",
        "vervaldatum_besluit",
        "zaakobject",
    ]
    datumkenmerk: Annotated[str, msgspec.Meta(max_length=80)] = ""
    einddatum_bekend: bool = False
    objecttype: Literal[
        "",
        "adres",
        "besluit",
        "buurt",
        "enkelvoudig_document",
        "gemeente",
        "gemeentelijke_openbare_ruimte",
        "huishouden",
        "inrichtingselement",
        "kadastrale_onroerende_zaak",
        "kunstwerkdeel",
        "maatschappelijke_activiteit",
        "medewerker",
        "natuurlijk_persoon",
        "niet_natuurlijk_persoon",
        "openbare_ruimte",
        "organisatorische_eenheid",
        "overige",
        "pand",
        "product",
        "spoorbaandeel",
        "status",
        "terrein_gebouwd_object",
        "terreindeel",
        "vestiging",
        "waterdeel",
        "wegdeel",
        "wijk",
        "woonplaats",
        "woz_deelobject",
        "woz_object",
        "woz_waarde",
        "zakelijk_recht",
    ] = ""
    """
    ``product`` is an Open Zaak addition, it's not in the VNG standard.
    """
    registratie: Annotated[str, msgspec.Meta(max_length=80)] = ""
    procestermijn: relativedelta | None = None  # ISO 8601 duration


#
# Structs
#


class ResultaatType(ZGWSchemaStruct):
    url: URL
    zaaktype: URL
    zaaktype_identificatie: str
    omschrijving: Annotated[str, msgspec.Meta(max_length=30)]
    resultaattypeomschrijving: URL
    """
    URL of the generic result type description in the Selectielijst API.
    """
    omschrijving_generiek: str
    """
    The ``omschrijving`` of the generic result type that ``resultaattypeomschrijving``
    points to.
    """
    selectielijstklasse: URL
    """
    URL of the result in the Selectielijst API. It must belong to the
    ``selectielijst_procestype`` of the case type.
    """
    toelichting: str = ""
    archiefnominatie: Archiefnominatie = ""
    archiefactietermijn: relativedelta | None = None  # ISO 8601 duration
    brondatum_archiefprocedure: BrondatumArchiefprocedure | None = None
    procesobjectaard: Annotated[str, msgspec.Meta(max_length=200)] | None = None
    indicatie_specifiek: bool | None = None
    """
    Deprecated in the Catalogi API 1.4.0.
    """
    procestermijn: relativedelta | None = None  # ISO 8601 duration
    catalogus: URL | None = None
    """
    Deprecated in the Catalogi API 1.4.0.
    """
    besluittypen: Sequence[URL] = ()
    besluittype_omschrijving: Sequence[str]
    informatieobjecttypen: Sequence[URL] = ()
    informatieobjecttype_omschrijving: Sequence[str]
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


class ResultaatTypeCreate(ZGWSchemaStruct):
    zaaktype: URL
    omschrijving: Annotated[str, msgspec.Meta(max_length=30)]
    resultaattypeomschrijving: URL
    """
    URL of the generic result type description in the Selectielijst API.
    """
    selectielijstklasse: URL
    """
    URL of the result in the Selectielijst API. It must belong to the
    ``selectielijst_procestype`` of the case type.
    """
    toelichting: str | UnsetType = UNSET
    archiefnominatie: Archiefnominatie | UnsetType = UNSET
    archiefactietermijn: relativedelta | None | UnsetType = UNSET  # ISO 8601 duration
    brondatum_archiefprocedure: BrondatumArchiefprocedure | None | UnsetType = UNSET
    procesobjectaard: (
        Annotated[str, msgspec.Meta(max_length=200)] | None | UnsetType
    ) = UNSET
    indicatie_specifiek: bool | None | UnsetType = UNSET
    """
    Deprecated in the Catalogi API 1.4.0.
    """
    procestermijn: relativedelta | None | UnsetType = UNSET  # ISO 8601 duration
    besluittypen: Sequence[URL] | UnsetType = UNSET
    informatieobjecttypen: Sequence[URL] | UnsetType = UNSET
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


class ResultaatTypeParams(PaginationParams):
    datum_geldigheid: date | UnsetType = UNSET
    status: ConceptStatus | UnsetType = UNSET
    zaaktype: URL | UnsetType = UNSET
    zaaktype_identificatie: str | UnsetType = UNSET


class ResultaatTypeResource(BaseResource):
    @operation("resultaattypen")
    def list(self, _url_path: str, *, params: ResultaatTypeParams | None = None):
        return (
            self.http_client.get(_url_path, params=as_params(params)),
            PaginatedResponseBody[ResultaatType],
        )

    @operation("resultaattypen/{uuid}")
    def retrieve(self, _url_path: str, *, uuid: UUID):
        return self.http_client.get(_url_path), ResultaatType

    @operation("resultaattypen")
    def create(self, _url_path: str, *, payload: ResultaatTypeCreate):
        """
        Create a "resultaattype" (result type) for a case type.

        Open Zaak validates the Selectielijst URLs by fetching them.
        """
        return (
            self.http_client.post(_url_path, json=as_json(payload)),
            ResultaatType,
        )
