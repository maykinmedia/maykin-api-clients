from typing import ClassVar

import msgspec
from ape_pie import APIClient
from ape_pie.typing import RequestKwargs
from requests.models import PreparedRequest, Request
from requests.structures import CaseInsensitiveDict

from .error_handling import ErrorClassesConfiguration
from .transforms import enc_hook

JSON_ENCODER = msgspec.json.Encoder(enc_hook=enc_hook)
"""
Encoder instance that can be re-used multiple times for minimal overhead.
"""


class BaseClient(APIClient):
    DEFAULT_ACCEPT_HEADER: ClassVar[str] = "application/json"
    """
    Default value for the ``Accept`` header, performing content negotiation.

    Replaces requests' default value of ``*/*``, but leaves explicitly passed ``Accept``
    header alone.
    """

    DEFAULT_JSON_CONTENT_TYPE_HEADER: ClassVar[str] = "application/json"
    """
    Content type header for JSON payloads.

    Defaults to ``application/json`` - you may want to override this if specific
    subtypes like ``application/hal+json`` are required.
    """

    ERROR_CLASSES: ClassVar[ErrorClassesConfiguration] = {}
    """
    Client-default configuration of the exceptions to raise for error responses.

    The exception classes describe the shape of the error response bodies, see
    :data:`maykin_api_clients.core.error_handling.ErrorClassesConfiguration`.

    Can be overridden per operation, if necessary.
    """

    def __init__(
        self,
        base_url: str,
        request_kwargs: RequestKwargs | None = None,
        **kwargs: object,  # subclasses may require additional configuration
    ):
        super().__init__(base_url, request_kwargs=request_kwargs, **kwargs)

        has_accept_header = False
        if request_kwargs is not None:
            # request_kwargs accepts plain dicts (!)
            init_headers = CaseInsensitiveDict(request_kwargs.get("headers", {}))
            has_accept_header = "Accept" in init_headers

        if not has_accept_header and self.headers["Accept"] == "*/*":
            self.headers["Accept"] = self.DEFAULT_ACCEPT_HEADER

    def prepare_request(self, request: Request) -> PreparedRequest:
        """
        Prepare the request for transmission, encoding JSON payloads with msgspec.

        A ``json`` payload (without ``data``) is encoded to bytes, and the
        ``Content-Type`` header defaults to :attr:`DEFAULT_JSON_CONTENT_TYPE_HEADER`
        unless the request already sets one. Everything else is handled by
        :meth:`requests.Session.prepare_request`.
        """
        if not request.data and (json := request.json) is not None:
            request.data = JSON_ENCODER.encode(json)
            assert isinstance(request.data, bytes)
            request.headers = {
                "Content-Type": self.DEFAULT_JSON_CONTENT_TYPE_HEADER,
                # if existing headers already define content type, then overwrite the
                # default from above due dicts keeping their assignment order
                **request.headers,
            }
            request.json = None
        return super().prepare_request(request)
