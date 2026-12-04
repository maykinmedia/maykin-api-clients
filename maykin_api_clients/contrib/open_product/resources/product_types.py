from collections.abc import Mapping, Sequence
from datetime import date, datetime
from types import NoneType
from typing import Annotated, Literal
from uuid import UUID

import msgspec

from maykin_api_clients.core import (
    UNSET,
    BaseResource,
    BaseSchemaStruct,
    UnsetType,
    as_json,
    as_params,
    operation,
)

from ..common import PaginatedResponseBody, PaginationParams
from ..typing import URN, ProductTypeAllowedStates
from .actions import BaseActie
from .attachments import BaseBestand
from .contacts import Contact
from .links import BaseLink
from .locations import Locatie
from .organisations import Organisatie
from .prices import BasePrijs
from .themes import BaseThema

type OrganisatieRol = Literal["", "leverancier"]

type ContactRol = Literal["", "relatiemanager", "contractmanager", "interncontact"]

#
# Nested resource strucs
#


class NestedThema(BaseThema):
    pass


class NestedOrganisatie(BaseSchemaStruct):
    rol: OrganisatieRol | UnsetType = UNSET
    organisatie: Organisatie


class NestedContact(BaseSchemaStruct):
    rol: ContactRol
    contact: Contact


class NestedPrijs(BasePrijs):
    pass


class NestedLink(BaseLink):
    pass


class NestedActie(BaseActie):
    pass


class NestedBestand(BaseBestand):
    pass


class NestedExterneCode(BaseSchemaStruct):
    naam: Annotated[str, msgspec.Meta(pattern=r"^[^:\[\]]+$", max_length=255)]
    code: Annotated[str, msgspec.Meta(pattern=r"^[^:\[\]]+$", max_length=255)]


class NestedParameter(BaseSchemaStruct):
    naam: Annotated[str, msgspec.Meta(pattern=r"^[^:\[\]]+$", max_length=255)]
    waarde: Annotated[str, msgspec.Meta(pattern=r"^[^:\[\]]+$", max_length=255)]


class ObjectSchema(BaseSchemaStruct):
    naam: Annotated[str, msgspec.Meta(max_length=200)]
    schema: Mapping[str, object]


class NestedResourceReference(BaseSchemaStruct):
    urn: URN | None = None
    url: Annotated[str, msgspec.Meta(max_length=200)] | None = None


class NestedOrganisatieCreate(BaseSchemaStruct):
    rol: OrganisatieRol = ""
    organisatie_uuid: UUID


class NestedContactCreate(BaseSchemaStruct):
    rol: ContactRol = ""
    contact_uuid: UUID


#
# Structs
#

type Doelgroep = Literal[
    "burgers",
    "interne_organisatie",
    "samenwerkingspartners",
    "bedrijven_en_instellingen",
]

# the pattern is not in the API spec for read operations
type ProductTypeCode = Annotated[str, msgspec.Meta(pattern=r"^[A-Z0-9-]+$")]


class ProductTypeBase(BaseSchemaStruct):
    naam: Annotated[str, msgspec.Meta(max_length=255)]
    code: ProductTypeCode
    uniforme_product_naam: str | None = None
    doelgroep: Doelgroep
    eigenaar: URN | None = None
    samenvatting: str
    externe_codes: Sequence[NestedExterneCode] | UnsetType = UNSET
    parameters: Sequence[NestedParameter] | UnsetType = UNSET
    publicatie_start_datum: date | None = None
    publicatie_eind_datum: date | None = None
    toegestane_statussen: Sequence[ProductTypeAllowedStates] | UnsetType = UNSET
    keywords: Sequence[Annotated[str, msgspec.Meta(max_length=100)]] | UnsetType = UNSET
    interne_opmerkingen: str | UnsetType = UNSET
    zaaktypen: Sequence[NestedResourceReference] | UnsetType = UNSET
    verzoektypen: Sequence[NestedResourceReference] | UnsetType = UNSET
    processen: Sequence[NestedResourceReference] | UnsetType = UNSET


class ProductType(ProductTypeBase):
    uuid: UUID
    themas: Sequence[NestedThema]
    locaties: Sequence[Locatie]
    organisaties: Sequence[NestedOrganisatie]
    contacten: Sequence[NestedContact]
    prijzen: Sequence[NestedPrijs]
    links: Sequence[NestedLink]
    acties: Sequence[NestedActie]
    bestanden: Sequence[NestedBestand]
    taal: str
    verbruiksobject_schema: ObjectSchema | None
    dataobject_schema: ObjectSchema | None
    gepubliceerd: bool
    aanmaak_datum: datetime
    update_datum: datetime


class ProductTypeWrite(ProductTypeBase):
    thema_uuids: Sequence[UUID]
    locatie_uuids: Sequence[UUID] | UnsetType = UNSET
    organisaties: Sequence[NestedOrganisatieCreate] | UnsetType = UNSET
    contacten: Sequence[NestedContactCreate] | UnsetType = UNSET
    verbruiksobject_schema_naam: str | UnsetType = UNSET
    dataobject_schema_naam: str | UnsetType = UNSET


ProductTypeCreate = ProductTypeWrite
"""
Payload shape to create a product type.
"""

ProductTypeUpdate = ProductTypeWrite
"""
Payload shape to fully replace a product type.
"""


class ProductTypeContent(BaseSchemaStruct):
    uuid: UUID
    taal: str
    content: str
    """
    User-facing content, in markdown.

    .. warning:: Keep in mind that markdown can contain arbitrary HTML according to the
       spec. Before displaying this, it should be properly defused to prevent XSS.
    """
    aanvullende_informatie: str | UnsetType = UNSET
    labels: Sequence[str] | UnsetType = UNSET


#
# Resource
#


class ProductTypeParams(PaginationParams):
    # these are some of the available query parameters, append when/if needed
    aanmaak_datum: datetime | UnsetType = UNSET
    code: ProductTypeCode | UnsetType = UNSET
    doelgroep: Doelgroep | UnsetType = UNSET
    gepubliceerd: bool | UnsetType = UNSET
    keywords: Sequence[str] | UnsetType = UNSET
    naam: str | UnsetType = UNSET
    naam__icontains: str | UnsetType = UNSET
    themas__naam: str | UnsetType = UNSET
    themas__uuid: UUID | UnsetType = UNSET
    toegestane_statussen: Sequence[ProductTypeAllowedStates] | UnsetType = UNSET


class ContentParams(BaseSchemaStruct):
    exclude_labels: Sequence[str] | UnsetType = UNSET
    labels: Sequence[str] | UnsetType = UNSET


class ProductTypeResource(BaseResource):
    @operation("producttypen/api/v1/producttypen")
    def list(self, _url_path: str, *, params: ProductTypeParams | None = None):
        return (
            self.http_client.get(_url_path, params=as_params(params)),
            PaginatedResponseBody[ProductType],
        )

    @operation("producttypen/api/v1/producttypen/{uuid}")
    def retrieve(self, _url_path: str, *, uuid: UUID):
        return (
            self.http_client.get(_url_path),
            ProductType,
        )

    @operation("producttypen/api/v1/producttypen")
    def create(self, _url_path: str, *, payload: ProductTypeCreate):
        return (
            self.http_client.post(_url_path, json=as_json(payload)),
            ProductType,
        )

    @operation("producttypen/api/v1/producttypen/{uuid}")
    def update(self, _url_path: str, *, uuid: UUID, payload: ProductTypeUpdate):
        return (
            self.http_client.put(_url_path, json=as_json(payload)),
            ProductType,
        )

    @operation("producttypen/api/v1/producttypen/{uuid}")
    def destroy(self, _url_path: str, *, uuid: UUID):
        return (
            self.http_client.delete(_url_path),
            NoneType,
        )

    @operation("producttypen/api/v1/producttypen/{uuid}/content")
    def list_content(
        self, _url_path, *, uuid: UUID, params: ContentParams | None = None
    ):
        return (
            self.http_client.get(_url_path, params=as_params(params)),
            Sequence[ProductTypeContent],
        )
