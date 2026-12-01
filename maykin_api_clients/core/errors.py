# DISCUSSION: an impressionistic sketch, just to get the discussion started.
# Error handling is still to be explored, see "First class error handling" in
# docs/philosophy.rst.
"""
Declare how error responses of an API are shaped.

Error declarations mirror the keys of the `OpenAPI responses object`_, so they can be
lifted from a spec almost verbatim:

.. code-block:: python

    errors = {
        404: NotFoundBody,
        "4XX": ClientErrorBody | ValidationErrorBody,
        "default": ErrorBody,
    }

The values are the types to decode the response body into - anything ``msgspec``
understands, including unions (note that msgspec only supports unions of multiple
structs when they're tagged).

.. _OpenAPI responses object: https://spec.openapis.org/oas/v3.0.3#responses-object
"""

import logging
from collections.abc import Mapping
from typing import Literal

import msgspec
import requests

from .exceptions import ClientResponseError

logger = logging.getLogger(__name__)

type StatusKey = int | Literal["1XX", "2XX", "3XX", "4XX", "5XX", "default"]

type ErrorMap = Mapping[StatusKey, object]
"""
Mapping of HTTP status (range) to the expected shape of the error response body.

The value is typed as ``object`` because unions (``A | B``) are not ``type`` instances.
Ideally this would be ``TypeForm[object]`` (PEP 747) once type checkers support it.
"""


_STATUS_RANGES: dict[int, StatusKey] = {
    1: "1XX",
    2: "2XX",
    3: "3XX",
    4: "4XX",
    5: "5XX",
}


def resolve_error_type(errors: ErrorMap, status_code: int) -> object | None:
    """
    Look up the declared error body type for a status code.

    The most specific match wins: the exact status code, then the status range
    (e.g. ``"4XX"``), then ``"default"``.
    """
    keys: list[StatusKey] = [status_code]
    if (range_key := _STATUS_RANGES.get(status_code // 100)) is not None:
        keys.append(range_key)
    keys.append("default")

    for key in keys:
        if key in errors:
            return errors[key]
    return None


def build_response_error(
    response: requests.Response, errors: ErrorMap
) -> ClientResponseError:
    """
    Build the exception for an error response, decoding the body if possible.

    Decoding failures of the error body are not raised - the error response itself
    is the more relevant information.
    """
    body: object = None
    if (error_type := resolve_error_type(errors, response.status_code)) is not None:
        try:
            body = msgspec.json.decode(response.content, type=error_type)
        except msgspec.DecodeError:  # also covers ValidationError
            logger.warning(
                "Error response body of %s %s does not match the declared type %r",
                response.request.method if response.request else "?",
                response.url,
                error_type,
                exc_info=True,
            )

    return ClientResponseError(
        f"{response.status_code} {response.reason} for url: {response.url}",
        response=response,
        body=body,
    )
