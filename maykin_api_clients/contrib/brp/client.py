from typing import NotRequired

from ape_pie import APIClient
from requests.structures import CaseInsensitiveDict
from requests.utils import default_headers
from typing_extensions import TypedDict

from .resources import PersonenResource

BRP_PROEFOMGEVING_URL = "https://proefomgeving.haalcentraal.nl/haalcentraal/api/brp/"
"""
The test environment (proefomgeving) of the BRP API, from the spec's ``servers``.
"""


class RequestKwargs(TypedDict, extra_items=object):
    headers: NotRequired[CaseInsensitiveDict[str]]


class BRPClient(APIClient):
    """
    Client for the Haal Centraal BRP API Personen (v2).

    There is no default ``base_url``: in production, the API is usually accessed
    through a (municipal) gateway rather than directly.
    """

    Personen = PersonenResource()

    def __init__(
        self,
        base_url: str,
        *,
        api_key: str = "",
        request_kwargs: RequestKwargs | None = None,
        **kwargs,
    ):
        request_kwargs = request_kwargs or {}
        self._set_default_headers(request_kwargs=request_kwargs, api_key=api_key)

        # FIXME: fix up type in ape-pie (together with context manager depth tracking)
        super().__init__(
            base_url=base_url,
            request_kwargs=request_kwargs,  # pyright: ignore[reportArgumentType]
            **kwargs,
        )

    def _set_default_headers(  # mutates the request_kwargs (!)
        self,
        *,
        request_kwargs: RequestKwargs,
        api_key: str,
    ) -> None:
        if "headers" not in request_kwargs:
            request_kwargs["headers"] = default_headers()
            request_kwargs["headers"]["User-Agent"] = "BRPClient"

        # TODO: verify the header name - the spec doesn't declare a security scheme.
        # The proefomgeving uses an API key in the ``X-API-KEY`` header; other
        # environments/gateways may authenticate differently (e.g. mTLS or OAuth),
        # which can be configured through ``request_kwargs``.
        if api_key:
            request_kwargs["headers"]["X-API-KEY"] = api_key
