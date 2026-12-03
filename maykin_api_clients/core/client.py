from typing import ClassVar

from ape_pie import APIClient
from ape_pie.typing import RequestKwargs
from requests.structures import CaseInsensitiveDict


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
