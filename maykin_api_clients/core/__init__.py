"""
Core building blocks that all clients, resources, structs... should build upon.

Keep API-specific code out of this package - instead create a subpackage in
:mod:`maykin_api_clients.contrib`.
"""

from .auth import TokenAuth, ZGWAuth
from .client import BaseClient
from .exceptions import (
    CallerError,
    ClientDecodeError,
    ClientError,
    ClientHTTPResponseError,
    ClientIOError,
    ClientTimeoutError,
)
from .operations import TypeParam, as_json, operation
from .query_params import ArrayStyle, BaseQueryParams, QueryParams, as_params
from .resources import BaseResource
from .structs import UNSET, BaseSchemaStruct, UnsetType

__all__ = [
    "UNSET",
    "ArrayStyle",
    "BaseClient",
    "BaseQueryParams",
    "BaseResource",
    "BaseSchemaStruct",
    "CallerError",
    "ClientDecodeError",
    "ClientError",
    "ClientHTTPResponseError",
    "ClientIOError",
    "ClientTimeoutError",
    "QueryParams",
    "TokenAuth",
    "TypeParam",
    "UnsetType",
    "ZGWAuth",
    "as_json",
    "as_params",
    "operation",
]
