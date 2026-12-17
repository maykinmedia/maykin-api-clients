"""
Core building blocks that all clients, resources, structs... should build upon.

Keep API-specific code out of this package - instead create a subpackage in
:mod:`maykin_api_clients.contrib`.
"""

from .auth import TokenAuth, ZGWAuth
from .client import BaseClient
from .exceptions import (
    ClientDecodeError,
    ClientError,
    ClientHTTPResponseError,
    ClientIOError,
    ProgrammerError,
)
from .operations import as_json, operation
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
    "ClientDecodeError",
    "ClientError",
    "ClientHTTPResponseError",
    "ClientIOError",
    "ProgrammerError",
    "QueryParams",
    "TokenAuth",
    "UnsetType",
    "ZGWAuth",
    "as_json",
    "as_params",
    "operation",
]
