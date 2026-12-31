"""
Exceptions for the error responses of the KvK APIs.

All KvK APIs declare the same error response body (:class:`ErrorResponseBody`), which
is available as :attr:`~maykin_api_clients.core.ClientHTTPResponseError.response_data`:

.. code-block:: python

    try:
        client.Basisprofiel.retrieve(kvk_nummer="69599084")
    except NotFound as exc:
        if (response_data := exc.response_data) is not None:
            ...  # response_data.fout

Note that a 401 response has an empty body, so its ``response_data`` is ``None``.
"""

from maykin_api_clients.core import ClientHTTPResponseError

from .common import ErrorResponseBody


class KvKResponseError(ClientHTTPResponseError[ErrorResponseBody]):
    """
    Base class for KvK error responses - raised for status codes without a dedicated
    exception class (e.g. a 500).
    """


class ValidationError(KvKResponseError):
    """
    HTTP 400 - invalid request, e.g. a malformed KvK-nummer.
    """


class AuthenticationFailed(KvKResponseError):
    """
    HTTP 401 - the API key is missing or invalid.

    The KvK responds with an empty body, so :attr:`response_data` is ``None``.
    """


class PermissionDenied(KvKResponseError):
    """
    HTTP 403 - the API key has no access to the requested API.
    """


class NotFound(KvKResponseError):
    """
    HTTP 404 - nothing was found, or the product can't be delivered.

    Note that Zoeken responds with a 404 (not an empty result) when nothing matches.
    """


class NotAcceptable(KvKResponseError):
    """
    HTTP 406 - the requested content type is not supported.
    """
