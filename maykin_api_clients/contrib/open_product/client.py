from typing import Literal

from ape_pie.typing import RequestKwargs
from requests.utils import default_user_agent

from ...core import BaseClient, TokenAuth
from .__version__ import __version__
from .product_types import (
    ContentLabelResource,
    PrijsResource,
    ProductTypeResource,
    ThemaResource,
)

_requests_default_user_agent = default_user_agent()


class OpenProductClient(BaseClient):
    Thema = ThemaResource()
    ProductType = ProductTypeResource()
    ContentLabel = ContentLabelResource()
    Prijs = PrijsResource()

    def __init__(
        self,
        base_url: str,
        request_kwargs: RequestKwargs | None = None,
        *,
        token: str = "",
        language_code: Literal["nl", "en"] = "nl",
        **kwargs,
    ):
        super().__init__(
            base_url=base_url,
            request_kwargs=request_kwargs,
            **kwargs,
        )

        self.headers["Accept-Language"] = language_code
        if self.headers.get("User-Agent") == _requests_default_user_agent:
            self.headers["User-Agent"] = f"OpenProductClient/{__version__}"
        if token and not self.auth:
            self.auth = TokenAuth(token=token)
