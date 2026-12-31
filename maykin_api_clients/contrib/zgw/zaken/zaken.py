from collections.abc import Sequence
from datetime import date, datetime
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
from ..typing import (
    URL,
    Archiefnominatie,
    RolOmschrijvingGeneriek,
    Vertrouwelijkheidaanduiding,
)
from ..utils import _extract_uuid_from_detail_resource_url
from .typing import BetrokkeneType, URLOrEmpty

type Archiefstatus = Literal[
    "nog_te_archiveren",
    "gearchiveerd",
    "gearchiveerd_procestermijn_onbekend",
    "overgedragen",
]

type Betalingsindicatie = Literal[
    "",
    "nvt",
    "gefactureerd",
    "gecrediteerd",
    "betaald",
    "nog_niet",
    "gedeeltelijk",
    "geheel",
]
"""
``gefactureerd``, ``gecrediteerd`` and ``betaald`` are Open Zaak additions,
``nog_niet``, ``gedeeltelijk`` and ``geheel`` are deprecated there.
"""

#
# Nested resource structs
#


class ZaakKenmerk(ZGWSchemaStruct):
    kenmerk: Annotated[str, msgspec.Meta(max_length=40)]
    bron: Annotated[str, msgspec.Meta(max_length=40)]


class Verlenging(ZGWSchemaStruct):
    reden: Annotated[str, msgspec.Meta(max_length=200)]
    duur: relativedelta  # ISO 8601 duration


class Opschorting(ZGWSchemaStruct):
    indicatie: bool
    reden: Annotated[str, msgspec.Meta(max_length=200)]
    eerdere_opschorting: bool


class RelevanteZaak(ZGWSchemaStruct):
    url: URL
    aard_relatie: Literal["vervolg", "onderwerp", "bijdrage", "overig"]
    overige_relatie: Annotated[str, msgspec.Meta(max_length=100)] = ""
    toelichting: Annotated[str, msgspec.Meta(max_length=255)] = ""


class Processobject(ZGWSchemaStruct):
    datumkenmerk: Annotated[str, msgspec.Meta(max_length=250)]
    identificatie: Annotated[str, msgspec.Meta(max_length=250)]
    objecttype: Annotated[str, msgspec.Meta(max_length=250)]
    registratie: Annotated[str, msgspec.Meta(max_length=250)]


#
# Structs
#


class Zaak(ZGWSchemaStruct):
    url: URL
    uuid: UUID
    identificatie: Annotated[str, msgspec.Meta(max_length=40)] = ""
    bronorganisatie: Annotated[str, msgspec.Meta(max_length=9)]
    omschrijving: Annotated[str, msgspec.Meta(max_length=80)] = ""
    toelichting: Annotated[str, msgspec.Meta(max_length=1000)] = ""
    zaaktype: URL
    registratiedatum: date
    verantwoordelijke_organisatie: Annotated[str, msgspec.Meta(max_length=9)]
    startdatum: date
    einddatum: date | None
    einddatum_gepland: date | None = None
    uiterlijke_einddatum_afdoening: date | None = None
    publicatiedatum: date | None = None
    laatst_gemuteerd: datetime
    laatst_geopend: datetime | None = None
    communicatiekanaal: URLOrEmpty = ""
    """
    URL of the communication channel in the Referentielijsten API.
    """
    communicatiekanaal_naam: Annotated[str, msgspec.Meta(max_length=250)] = ""
    producten_of_diensten: Sequence[URL] = ()
    vertrouwelijkheidaanduiding: Vertrouwelijkheidaanduiding
    betalingsindicatie: Betalingsindicatie = ""
    betalingsindicatie_weergave: str
    laatste_betaaldatum: datetime | None = None
    zaakgeometrie: dict[str, object] | None = None
    """
    GeoJSON geometry, not modelled further.
    """
    verlenging: Verlenging | None = None
    opschorting: Opschorting | None = None
    selectielijstklasse: URLOrEmpty = ""
    """
    URL of the result in the Selectielijst API.
    """
    hoofdzaak: URL | None = None
    deelzaken: Sequence[URL]
    relevante_andere_zaken: Sequence[RelevanteZaak] = ()
    """
    Deprecated in Open Zaak in favour of ``gerelateerdeZaken``.
    """
    eigenschappen: Sequence[URL]
    rollen: Sequence[URL]
    status: URL | None
    zaakinformatieobjecten: Sequence[URL]
    zaakobjecten: Sequence[URL]
    kenmerken: Sequence[ZaakKenmerk] = ()
    archiefnominatie: Archiefnominatie | None = None
    archiefstatus: Archiefstatus
    archiefactiedatum: date | None = None
    resultaat: URL | None
    opdrachtgevende_organisatie: Annotated[str, msgspec.Meta(max_length=9)] = ""
    processobjectaard: Annotated[str, msgspec.Meta(max_length=200)] | None = None
    startdatum_bewaartermijn: date | None = None
    processobject: Processobject | None = None

    @property
    def is_closed(self) -> bool:
        """
        Determine if the case is closed.

        A closed case is defined as a case that has its end date ("einddatum") set. The
        Zaken API is responsible for setting the end date when the final status is set
        on the case.
        """
        return self.einddatum is not None

    @property
    def zaaktype_uuid(self) -> UUID:
        """The UUID of the case type, taken from the end of its URL."""
        return _extract_uuid_from_detail_resource_url(self.zaaktype)

    @property
    def status_uuid(self) -> UUID | None:
        if self.status is None:
            return None
        return _extract_uuid_from_detail_resource_url(self.status)

    @property
    def resultaat_uuid(self) -> UUID | None:
        if self.resultaat is None:
            return None
        return _extract_uuid_from_detail_resource_url(self.resultaat)


class ZaakCreate(ZGWSchemaStruct):
    zaaktype: URL
    bronorganisatie: Annotated[str, msgspec.Meta(max_length=9)]
    verantwoordelijke_organisatie: Annotated[str, msgspec.Meta(max_length=9)]
    startdatum: date
    identificatie: Annotated[str, msgspec.Meta(max_length=40)] | UnsetType = UNSET
    omschrijving: Annotated[str, msgspec.Meta(max_length=80)] | UnsetType = UNSET
    toelichting: Annotated[str, msgspec.Meta(max_length=1000)] | UnsetType = UNSET
    registratiedatum: date | UnsetType = UNSET
    einddatum_gepland: date | None | UnsetType = UNSET
    uiterlijke_einddatum_afdoening: date | None | UnsetType = UNSET
    publicatiedatum: date | None | UnsetType = UNSET
    communicatiekanaal: URLOrEmpty | UnsetType = UNSET
    """
    URL of the communication channel in the Referentielijsten API.
    """
    communicatiekanaal_naam: (
        Annotated[str, msgspec.Meta(max_length=250)] | UnsetType
    ) = UNSET
    producten_of_diensten: Sequence[URL] | UnsetType = UNSET
    vertrouwelijkheidaanduiding: Vertrouwelijkheidaanduiding | UnsetType = UNSET
    betalingsindicatie: Betalingsindicatie | UnsetType = UNSET
    hoofdzaak: URL | None | UnsetType = UNSET
    relevante_andere_zaken: Sequence[RelevanteZaak] | UnsetType = UNSET
    """
    Deprecated in Open Zaak in favour of ``gerelateerdeZaken``.
    """
    kenmerken: Sequence[ZaakKenmerk] | UnsetType = UNSET
    opdrachtgevende_organisatie: (
        Annotated[str, msgspec.Meta(max_length=9)] | UnsetType
    ) = UNSET


#
# Resource
#

CRS = "EPSG:4326"
"""
The Zaken API refuses requests on cases without this header, even when there's no
geometry.
"""


class ZaakParams(PaginationParams):
    bronorganisatie: str | UnsetType = UNSET
    identificatie: str | UnsetType = UNSET
    zaaktype: URL | UnsetType = UNSET
    archiefstatus: Archiefstatus | UnsetType = UNSET
    startdatum: date | UnsetType = UNSET
    startdatum__gte: date | UnsetType = UNSET
    startdatum__lte: date | UnsetType = UNSET
    einddatum__isnull: bool | UnsetType = UNSET
    rol__betrokkene_type: BetrokkeneType | UnsetType = UNSET
    rol__omschrijving_generiek: RolOmschrijvingGeneriek | UnsetType = UNSET
    rol__betrokkene_identificatie__medewerker__identificatie: str | UnsetType = UNSET
    status__statustype: URL | UnsetType = UNSET
    ordering: str | UnsetType = UNSET


class ZaakResource(BaseResource):
    @operation("zaken")
    def list(self, _url_path: str, *, params: ZaakParams | None = None):
        return (
            self.http_client.get(
                _url_path, params=as_params(params), headers={"Accept-Crs": CRS}
            ),
            PaginatedResponseBody[Zaak],
        )

    @operation("zaken/{uuid}")
    def retrieve(self, _url_path: str, *, uuid: UUID):
        return self.http_client.get(_url_path, headers={"Accept-Crs": CRS}), Zaak

    @operation("zaken")
    def create(self, _url_path: str, *, payload: ZaakCreate):
        """
        Create a "zaak" (case).

        The case type has to be published.
        """
        return (
            self.http_client.post(
                _url_path,
                json=as_json(payload),
                headers={"Accept-Crs": CRS, "Content-Crs": CRS},
            ),
            Zaak,
        )
