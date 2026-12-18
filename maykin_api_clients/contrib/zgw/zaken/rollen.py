from collections.abc import Sequence
from datetime import date, datetime
from typing import Annotated, ClassVar, Literal, dataclass_transform
from uuid import UUID

import msgspec
from typing_extensions import TypeForm

from maykin_api_clients.core import (
    UNSET,
    BaseResource,
    UnsetType,
    as_json,
    as_params,
    operation,
)
from maykin_api_clients.core.structs import SchemaStructMeta

from ..common import PaginatedResponseBody, PaginationParams, ZGWSchemaStruct
from ..typing import URL, RolOmschrijvingGeneriek
from .typing import BetrokkeneType, URLOrEmpty

type IndicatieMachtiging = Literal["", "gemachtigde", "machtiginggever"]

#
# Nested resource structs
#


class ContactPersoonRol(ZGWSchemaStruct):
    naam: Annotated[str, msgspec.Meta(max_length=200)]
    emailadres: Annotated[str, msgspec.Meta(max_length=254)] = ""
    functie: Annotated[str, msgspec.Meta(max_length=50)] = ""
    telefoonnummer: Annotated[str, msgspec.Meta(max_length=20)] = ""


class MedewerkerIdentificatie(ZGWSchemaStruct):
    identificatie: Annotated[str, msgspec.Meta(max_length=128)] = ""
    achternaam: Annotated[str, msgspec.Meta(max_length=200)] = ""
    voorletters: Annotated[str, msgspec.Meta(max_length=20)] = ""
    voorvoegsel_achternaam: Annotated[str, msgspec.Meta(max_length=10)] = ""


#
# Structs
#


@dataclass_transform(kw_only_default=True)
class RolMeta(SchemaStructMeta):
    """
    Expose the tag of each role struct as its ``betrokkene_type``.
    """

    def __new__(mcls, name, bases, namespace, **struct_config):
        tag: BetrokkeneType | None = struct_config.get("tag")
        cls = super().__new__(mcls, name, bases, namespace, **struct_config)
        if tag:
            assert issubclass(cls, BaseRol)
            cls.betrokkene_type = tag
        return cls


class BaseRol(ZGWSchemaStruct, metaclass=RolMeta, tag_field="betrokkeneType"):
    """
    Base class for the roles, one subclass per ``betrokkeneType``.

    Only :class:`MedewerkerRol` has a typed ``betrokkene_identificatie``, as we only
    work with employees. The other types are there so roles added by other systems
    (e.g. the applicant) still load.
    """

    url: URL
    betrokkene_type: ClassVar[BetrokkeneType]
    """
    The type of the person or organisation, which decides the role's subclass.
    """
    uuid: UUID
    zaak: URL
    betrokkene: URLOrEmpty = ""
    """
    URL of the person or organisation in another API, e.g. the BRP or HR.
    """
    afwijkende_naam_betrokkene: Annotated[str, msgspec.Meta(max_length=625)] = ""
    roltype: URL
    omschrijving: str
    omschrijving_generiek: RolOmschrijvingGeneriek
    roltoelichting: Annotated[str, msgspec.Meta(max_length=1000)] = ""
    registratiedatum: datetime
    indicatie_machtiging: IndicatieMachtiging = ""
    contactpersoon_rol: ContactPersoonRol | None = None
    statussen: Sequence[URL]
    begin_geldigheid: date | None = None
    einde_geldigheid: date | None = None


class MedewerkerRol(BaseRol, tag="medewerker"):
    betrokkene_identificatie: MedewerkerIdentificatie | None = None


class NatuurlijkPersoonRol(BaseRol, tag="natuurlijk_persoon"):
    betrokkene_identificatie: dict[str, object] | None = None


class NietNatuurlijkPersoonRol(BaseRol, tag="niet_natuurlijk_persoon"):
    betrokkene_identificatie: dict[str, object] | None = None


class VestigingRol(BaseRol, tag="vestiging"):
    betrokkene_identificatie: dict[str, object] | None = None


class OrganisatorischeEenheidRol(BaseRol, tag="organisatorische_eenheid"):
    betrokkene_identificatie: dict[str, object] | None = None


type Rol = (
    MedewerkerRol
    | NatuurlijkPersoonRol
    | NietNatuurlijkPersoonRol
    | VestigingRol
    | OrganisatorischeEenheidRol
)

# Pyright infers a bare ``Rol`` in an operation's (unannotated) return value as
# ``TypeAliasType``, which loses the union. Annotating it as a ``TypeForm`` keeps it.
_ROL: TypeForm[Rol] = Rol


class MedewerkerRolCreate(
    ZGWSchemaStruct, tag_field="betrokkeneType", tag="medewerker"
):
    zaak: URL
    roltype: URL
    roltoelichting: Annotated[str, msgspec.Meta(max_length=1000)] | UnsetType = UNSET
    betrokkene_identificatie: MedewerkerIdentificatie | UnsetType = UNSET
    betrokkene: URLOrEmpty | UnsetType = UNSET
    """
    URL of the person or organisation in another API, e.g. the BRP or HR.
    """
    afwijkende_naam_betrokkene: (
        Annotated[str, msgspec.Meta(max_length=625)] | UnsetType
    ) = UNSET
    indicatie_machtiging: IndicatieMachtiging | UnsetType = UNSET
    contactpersoon_rol: ContactPersoonRol | None | UnsetType = UNSET
    begin_geldigheid: date | None | UnsetType = UNSET
    einde_geldigheid: date | None | UnsetType = UNSET

    betrokkene_type: ClassVar[BetrokkeneType] = "medewerker"


#
# Resource
#


class RolParams(PaginationParams):
    zaak: URL | UnsetType = UNSET
    roltype: URL | UnsetType = UNSET
    betrokkene: URL | UnsetType = UNSET
    betrokkene_type: BetrokkeneType | UnsetType = UNSET
    omschrijving: str | UnsetType = UNSET
    omschrijving_generiek: RolOmschrijvingGeneriek | UnsetType = UNSET
    betrokkene_identificatie__medewerker__identificatie: str | UnsetType = UNSET


class RolResource(BaseResource):
    @operation("rollen")
    def list(self, _url_path: str, *, params: RolParams | None = None):
        return (
            self.http_client.get(_url_path, params=as_params(params)),
            PaginatedResponseBody[Rol],
        )

    @operation("rollen/{uuid}")
    def retrieve(self, _url_path: str, *, uuid: UUID):
        return self.http_client.get(_url_path), _ROL

    @operation("rollen")
    def create(self, _url_path: str, *, payload: MedewerkerRolCreate):
        """
        Create a "rol" (role) for an employee on a "zaak" (case).

        Only employee roles for now.
        """
        return self.http_client.post(_url_path, json=as_json(payload)), _ROL
