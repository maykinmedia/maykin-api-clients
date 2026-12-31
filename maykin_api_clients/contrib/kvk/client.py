from typing import ClassVar

from ape_pie.typing import RequestKwargs
from requests.utils import default_user_agent

from maykin_api_clients.core import BaseClient
from maykin_api_clients.core.error_handling import ErrorClassesConfiguration

from .__version__ import __version__
from .basisprofiel import (
    BasisprofielResource,
    EigenaarResource,
    HoofdvestigingResource,
    VestigingenResource,
)
from .exceptions import (
    AuthenticationFailed,
    KvKResponseError,
    NotAcceptable,
    NotFound,
    PermissionDenied,
    ValidationError,
)
from .naamgeving import NaamgevingResource
from .vestigingsprofiel import VestigingsprofielResource
from .zoeken import ZoekenResource

# The KvK APIs are versioned independently (e.g. Basisprofiel is v1, Zoeken is v2),
# so the version is part of each resource's paths rather than the base URL.
KVK_PRODUCTION_URL = "https://api.kvk.nl/api/"
KVK_TEST_URL = "https://api.kvk.nl/test/api/"

# NOTE: both environments use the "Staat der Nederlanden Private Root CA – G1"
# certificate chain, which is not in the certifi bundle. Pass ``verify=...`` via
# ``request_kwargs``.

_requests_default_user_agent = default_user_agent()


class KvKClient(BaseClient):
    """
    Client for the KvK APIs.
    """

    ERROR_CLASSES: ClassVar[ErrorClassesConfiguration] = {
        400: ValidationError,
        401: AuthenticationFailed,
        403: PermissionDenied,
        404: NotFound,
        406: NotAcceptable,
        "4xx": KvKResponseError,
        "5xx": KvKResponseError,
    }

    # Basisprofiel API
    Basisprofiel = BasisprofielResource()
    Eigenaar = EigenaarResource()
    Hoofdvestiging = HoofdvestigingResource()
    Vestigingen = VestigingenResource()
    # Naamgeving API
    Naamgeving = NaamgevingResource()
    # Vestigingsprofiel API
    Vestigingsprofiel = VestigingsprofielResource()
    # Zoeken API
    Zoeken = ZoekenResource()

    def __init__(
        self,
        base_url: str = KVK_PRODUCTION_URL,
        request_kwargs: RequestKwargs | None = None,
        *,
        api_key: str,
        **kwargs,
    ):
        super().__init__(base_url=base_url, request_kwargs=request_kwargs, **kwargs)

        self.headers["apikey"] = api_key
        if self.headers.get("User-Agent") == _requests_default_user_agent:
            self.headers["User-Agent"] = f"{type(self).__name__}/{__version__}"
