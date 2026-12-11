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
    InformatieObjectTypeParams,
    InformatieObjectTypeResource,
)
from .resultaattypen import (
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
    ZaakType,
    ZaakTypeCreate,
    ZaakTypeParams,
    ZaakTypeResource,
)

__all__ = [
    "Catalogus",
    "CatalogusCreate",
    "CatalogusParams",
    "CatalogusResource",
    "InformatieObjectType",
    "InformatieObjectTypeCreate",
    "InformatieObjectTypeParams",
    "InformatieObjectTypeResource",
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
]
