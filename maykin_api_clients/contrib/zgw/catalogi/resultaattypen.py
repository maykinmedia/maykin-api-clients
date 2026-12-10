from collections.abc import Sequence
from datetime import date
from typing import Literal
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
from ..typing import URL, Archiefnominatie
from .common import BrondatumArchiefprocedure
from .typing import ConceptStatus


class ResultaatType(ZGWSchemaStruct):
    url: str
    zaaktype: str
    zaaktype_identificatie: str
    omschrijving: str
    resultaattypeomschrijving: str
    omschrijving_generiek: str
    selectielijstklasse: str
    toelichting: str = ""
    archiefnominatie: Archiefnominatie | Literal[""] = ""
    archiefactietermijn: str | None = None
    brondatum_archiefprocedure: BrondatumArchiefprocedure | None = None
    procesobjectaard: str = ""
    indicatie_specifiek: bool | None = None
    procestermijn: str | None = None
    catalogus: str
    besluittypen: Sequence[str] = ()
    besluittype_omschrijving: Sequence[str]
    informatieobjecttypen: Sequence[str] = ()
    informatieobjecttype_omschrijving: Sequence[str]
    begin_geldigheid: date | None = None
    einde_geldigheid: date | None = None
    begin_object: date | None
    einde_object: date | None


class ResultaatTypeCreate(ZGWSchemaStruct):
    zaaktype: URL
    omschrijving: str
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
    archiefnominatie: Archiefnominatie | Literal[""] | UnsetType = UNSET
    archiefactietermijn: str | None | UnsetType = UNSET
    brondatum_archiefprocedure: BrondatumArchiefprocedure | None | UnsetType = UNSET
    procesobjectaard: str | UnsetType = UNSET
    indicatie_specifiek: bool | None | UnsetType = UNSET
    procestermijn: str | None | UnsetType = UNSET
    besluittypen: Sequence[URL] | UnsetType = UNSET
    informatieobjecttypen: Sequence[URL] | UnsetType = UNSET
    begin_geldigheid: date | None | UnsetType = UNSET
    einde_geldigheid: date | None | UnsetType = UNSET


RESULTAATTYPE_LIST = "resultaattypen"
RESULTAATTYPE_DETAIL = "resultaattypen/{uuid}"


class ResultaatTypeParams(PaginationParams):
    datum_geldigheid: date | UnsetType = UNSET
    status: ConceptStatus | UnsetType = UNSET
    zaaktype: str | UnsetType = UNSET
    zaaktype_identificatie: str | UnsetType = UNSET


class ResultaatTypeResource(BaseResource):
    @operation(RESULTAATTYPE_LIST)
    def list(self, _url_path: str, *, params: ResultaatTypeParams | None = None):
        return (
            self.http_client.get(_url_path, params=as_params(params)),
            PaginatedResponseBody[ResultaatType],
        )

    @operation(RESULTAATTYPE_DETAIL)
    def retrieve(self, _url_path: str, *, uuid: UUID):
        return self.http_client.get(_url_path), ResultaatType

    @operation(RESULTAATTYPE_LIST)
    def create(self, _url_path: str, *, payload: ResultaatTypeCreate):
        """
        Open Zaak validates the Selectielijst URLs by fetching them.
        """
        return (
            self.http_client.post(_url_path, json=as_json(payload)),
            ResultaatType,
        )
