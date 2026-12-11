"""
Resources and structs for the Catalogi API.
"""

from .catalogussen import (
    CATALOGUS_DETAIL,
    Catalogus,
    CatalogusCreate,
    CatalogusParams,
    CatalogusResource,
)
from .informatieobjecttypen import (
    INFORMATIEOBJECTTYPE_DETAIL,
    InformatieObjectType,
    InformatieObjectTypeCreate,
    InformatieObjectTypeParams,
    InformatieObjectTypeResource,
)
from .resultaattypen import (
    RESULTAATTYPE_DETAIL,
    ResultaatType,
    ResultaatTypeCreate,
    ResultaatTypeParams,
    ResultaatTypeResource,
)
from .roltypen import (
    ROLTYPE_DETAIL,
    RolType,
    RolTypeCreate,
    RolTypeParams,
    RolTypeResource,
)
from .statustypen import (
    STATUSTYPE_DETAIL,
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
    ZAAKTYPE_DETAIL,
    ZaakType,
    ZaakTypeCreate,
    ZaakTypeParams,
    ZaakTypeResource,
)

__all__ = [
    "CATALOGUS_DETAIL",
    "INFORMATIEOBJECTTYPE_DETAIL",
    "RESULTAATTYPE_DETAIL",
    "ROLTYPE_DETAIL",
    "STATUSTYPE_DETAIL",
    "ZAAKTYPE_DETAIL",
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
