"""
Resources and structs for the Catalogi API.
"""

from .catalogussen import (
    Catalogus,
    CatalogusCreate,
    CatalogusParams,
    CatalogusResource,
)
from .informatieobjecttypen import (
    InformatieObjectType,
    InformatieObjectTypeCreate,
    InformatieObjectTypeOmschrijvingGeneriek,
    InformatieObjectTypeParams,
    InformatieObjectTypeResource,
)
from .resultaattypen import (
    BrondatumArchiefprocedure,
    ResultaatType,
    ResultaatTypeCreate,
    ResultaatTypeParams,
    ResultaatTypeResource,
)
from .roltypen import (
    RolType,
    RolTypeCreate,
    RolTypeParams,
    RolTypeResource,
)
from .statustypen import (
    CheckListItem,
    StatusType,
    StatusTypeCreate,
    StatusTypeParams,
    StatusTypeResource,
)
from .zaaktype_informatieobjecttypen import (
    ZaakTypeInformatieObjectType,
    ZaakTypeInformatieObjectTypeCreate,
    ZaakTypeInformatieObjectTypeResource,
)
from .zaaktypen import (
    BronCatalogus,
    BronZaakType,
    ReferentieProces,
    ZaakType,
    ZaakTypeCreate,
    ZaakTypenRelatie,
    ZaakTypeParams,
    ZaakTypeResource,
)

__all__ = [
    "BronCatalogus",
    "BronZaakType",
    "BrondatumArchiefprocedure",
    "Catalogus",
    "CatalogusCreate",
    "CatalogusParams",
    "CatalogusResource",
    "CheckListItem",
    "InformatieObjectType",
    "InformatieObjectTypeCreate",
    "InformatieObjectTypeOmschrijvingGeneriek",
    "InformatieObjectTypeParams",
    "InformatieObjectTypeResource",
    "ReferentieProces",
    "ResultaatType",
    "ResultaatTypeCreate",
    "ResultaatTypeParams",
    "ResultaatTypeResource",
    "RolType",
    "RolTypeCreate",
    "RolTypeParams",
    "RolTypeResource",
    "StatusType",
    "StatusTypeCreate",
    "StatusTypeParams",
    "StatusTypeResource",
    "ZaakType",
    "ZaakTypeCreate",
    "ZaakTypeInformatieObjectType",
    "ZaakTypeInformatieObjectTypeCreate",
    "ZaakTypeInformatieObjectTypeResource",
    "ZaakTypeParams",
    "ZaakTypeResource",
    "ZaakTypenRelatie",
]
