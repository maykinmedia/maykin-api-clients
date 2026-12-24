from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Annotated, Literal

import msgspec

from .exceptions import ClientHTTPResponseError
from .structs import BaseSchemaStruct

type ErrorCode = Literal["4xx", "5xx"] | Annotated[int, msgspec.Meta(gt=399, lt=600)]
"""
Supported error codes: integers between [400, 599], or categories like ``4xx``/``5xx``.
"""

type ErrorClassesConfiguration = Mapping[
    ErrorCode, type[ClientHTTPResponseError[BaseSchemaStruct]]
]
"""
Mapping of error code to the exception class to raise for it.

The code can be a literal integer in the [400, 599] range, or the umbrella aliases
`"4xx"` or `"5xx"`. Whenever an error is encountered, the most specific configuration
will be used.

The exception class declares the shape of the error response body through its type
parameter, so catching it documents the type of
:attr:`~maykin_api_clients.core.ClientHTTPResponseError.response_data`:

.. code-block:: python

    class PermissionDenied(ClientHTTPResponseError[ErrorShape]):
        pass

Error shapes must inherit from :class:`~maykin_api_clients.core.BaseSchemaStruct`.
"""


def get_error_class(
    status_code: int, configs: Sequence[ErrorClassesConfiguration]
) -> type[ClientHTTPResponseError[BaseSchemaStruct]]:
    """
    Look up the most specific exception class for the status code.

    Each error class configuration in the configs is tried in order. Whenever a match
    is found, it is returned. The configs must be ordered with the preferred mapping
    first and fallbacks last.

    Note that if a status code matches a category mapping like 4xx or 5xx in a higher
    priority config matches while an exact status-code match in a lower piority mapping
    is present, the former will be used.

    Falls back to :class:`ClientHTTPResponseError`, which does not decode the response
    body.
    """
    for config in configs:
        if (exc_cls := config.get(status_code)) is not None:
            return exc_cls
        if 400 <= status_code <= 499 and (exc_cls := config.get("4xx")) is not None:
            return exc_cls
        if 500 <= status_code <= 599 and (exc_cls := config.get("5xx")) is not None:
            return exc_cls
    return ClientHTTPResponseError
