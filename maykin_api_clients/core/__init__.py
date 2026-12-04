"""
Core building blocks that all clients, resources, structs... should build upon.

Keep API-specific code out of this package - instead create a subpackage in
:mod:`maykin_api_clients.contrib`.
"""

from .auth import TokenAuth, ZGWAuth
from .client import BaseClient
from .exceptions import ClientError, ClientIOError, ClientResponseError
from .operations import as_json, as_params, operation
from .resources import BaseResource
from .structs import UNSET, BaseSchemaStruct, UnsetType

__all__ = [
    "UNSET",
    "BaseClient",
    "BaseResource",
    "BaseSchemaStruct",
    "ClientError",
    "ClientIOError",
    "ClientResponseError",
    "TokenAuth",
    "UnsetType",
    "ZGWAuth",
    "as_json",
    "as_params",
    "operation",
]
