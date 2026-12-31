from typing import ClassVar

from ape_pie.typing import RequestKwargs
from requests.utils import default_user_agent

from maykin_api_clients.core import BaseClient, ZGWAuth

from .catalogi import (
    CatalogusResource,
    InformatieObjectTypeResource,
    ResultaatTypeResource,
    RolTypeResource,
    StatusTypeResource,
    ZaakTypeInformatieObjectTypeResource,
    ZaakTypeResource,
)
from .zaken import ResultaatResource, RolResource, StatusResource, ZaakResource

_requests_default_user_agent = default_user_agent()


class ZGWClient(BaseClient):
    """
    Base client for the ZGW APIs.

    ``base_url`` is the API root, e.g. ``https://open-zaak.example.com/zaken/api/v1/``.

    Pass ``client_id`` and ``secret`` to authenticate with a ZGW JWT, or pass ``auth``
    in ``request_kwargs`` (e.g. through :meth:`configure_from` with a zgw-consumers
    service), which takes precedence.

    ``user_id`` and ``user_representation`` go into the JWT, and the API records them
    in its audit trail. Pass the user on whose behalf the requests are made.
    """

    version: ClassVar[str]
    """
    The version of the client, sent in the User-Agent. Each client is versioned
    separately: it says which resources and operations the client supports, it's not
    the version of the package or of the API.
    """

    def __init__(
        self,
        base_url: str,
        request_kwargs: RequestKwargs | None = None,
        *,
        client_id: str = "",
        secret: str = "",
        user_id: str = "",
        user_representation: str = "",
        **kwargs,
    ):
        super().__init__(base_url=base_url, request_kwargs=request_kwargs, **kwargs)

        if self.headers.get("User-Agent") == _requests_default_user_agent:
            self.headers["User-Agent"] = f"{type(self).__name__}/{self.version}"
        if client_id and secret and not self.auth:
            self.auth = ZGWAuth(
                client_id=client_id,
                secret=secret,
                user_id=user_id,
                user_representation=user_representation,
            )


class CatalogiClient(ZGWClient):
    """
    Client for the Catalogi API, e.g. ``https://open-zaak.example.com/catalogi/api/v1/``.
    """

    version = "0.1.0"

    Catalogus = CatalogusResource()
    ZaakType = ZaakTypeResource()
    InformatieObjectType = InformatieObjectTypeResource()
    StatusType = StatusTypeResource()
    RolType = RolTypeResource()
    ResultaatType = ResultaatTypeResource()
    ZaakTypeInformatieObjectType = ZaakTypeInformatieObjectTypeResource()


class ZakenClient(ZGWClient):
    """
    Client for the Zaken API, e.g. ``https://open-zaak.example.com/zaken/api/v1/``.
    """

    version = "0.2.0"

    Zaak = ZaakResource()
    Status = StatusResource()
    Rol = RolResource()
    Resultaat = ResultaatResource()
