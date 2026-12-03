from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from urllib.parse import urljoin

from ape_pie import APIClient
from requests.auth import AuthBase


@dataclass(frozen=True)
class ServiceHandle:
    """
    What tests (and seeders) need to talk to a service.

    Where the service is and how to authenticate. Works the same whether the service is
    live or replayed from cassettes.
    """

    name: str
    base_url: str
    auth: AuthBase
    _reset: Callable[[], None] = field(default=lambda: None, repr=False)

    def reset(self) -> None:
        """
        Restore the service to its baseline.

        A no-op when replaying cassettes.
        """
        self._reset()

    def api_client[C: APIClient](
        self, client_class: type[C] = APIClient, *, path: str = ""
    ) -> C:
        """
        Instantiate an (ape-pie based) API client for the service.

        :param path: Relative to the base URL, e.g. ``"klantinteracties/api/v1/"``.
        """
        return client_class(urljoin(self.base_url, path), {"auth": self.auth})
