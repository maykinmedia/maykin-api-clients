"""
Resources and structs for the "producttypen" API of Open Product.
"""

from .content_labels import ContentLabel, ContentLabelResource
from .prices import Prijs, PrijsParams, PrijsResource
from .product_types import (
    ContentParams,
    ProductType,
    ProductTypeCreate,
    ProductTypeParams,
    ProductTypeResource,
    ProductTypeUpdate,
)
from .themes import Thema, ThemaParams, ThemaResource

__all__ = [
    "ContentLabel",
    "ContentLabelResource",
    "ContentParams",
    "Prijs",
    "PrijsParams",
    "PrijsResource",
    "ProductType",
    "ProductTypeCreate",
    "ProductTypeParams",
    "ProductTypeResource",
    "ProductTypeUpdate",
    "Thema",
    "ThemaParams",
    "ThemaResource",
]
