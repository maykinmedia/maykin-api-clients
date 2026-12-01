from maykin_api_clients.core import operation

from ..common import KvKResource
from .structs import Naamgeving


class NaamgevingResource(KvKResource):
    @operation("v1/naamgevingen/kvknummer/{kvk_nummer}")
    def retrieve(self, _url_path: str, *, kvk_nummer: str):  # 8 digits
        return self.http_client.get(_url_path), Naamgeving
