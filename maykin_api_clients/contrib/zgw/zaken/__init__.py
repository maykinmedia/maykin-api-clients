"""
Resources and structs for the Zaken API.
"""

from .resultaten import Resultaat, ResultaatCreate, ResultaatParams, ResultaatResource
from .rollen import (
    BaseRol,
    ContactPersoonRol,
    MedewerkerIdentificatie,
    MedewerkerRol,
    MedewerkerRolCreate,
    NatuurlijkPersoonRol,
    NietNatuurlijkPersoonRol,
    OrganisatorischeEenheidRol,
    Rol,
    RolParams,
    RolResource,
    VestigingRol,
)
from .statussen import (
    Status,
    StatusCreate,
    StatusParams,
    StatusResource,
)
from .zaken import (
    Opschorting,
    Processobject,
    RelevanteZaak,
    Verlenging,
    Zaak,
    ZaakCreate,
    ZaakKenmerk,
    ZaakParams,
    ZaakResource,
)

__all__ = [
    "BaseRol",
    "ContactPersoonRol",
    "MedewerkerIdentificatie",
    "MedewerkerRol",
    "MedewerkerRolCreate",
    "NatuurlijkPersoonRol",
    "NietNatuurlijkPersoonRol",
    "Opschorting",
    "OrganisatorischeEenheidRol",
    "Processobject",
    "RelevanteZaak",
    "Resultaat",
    "ResultaatCreate",
    "ResultaatParams",
    "ResultaatResource",
    "Rol",
    "RolParams",
    "RolResource",
    "Status",
    "StatusCreate",
    "StatusParams",
    "StatusResource",
    "Verlenging",
    "VestigingRol",
    "Zaak",
    "ZaakCreate",
    "ZaakKenmerk",
    "ZaakParams",
    "ZaakResource",
]
