from maykin_api_clients.core import operation

from ..common import KvKResource, as_kvk_params
from .parameters import ZoekenQuery
from .structs import Resultaat


class ZoekenResource(KvKResource):
    # NOTE: the API responds with 404 (not an empty result) when nothing matches
    @operation("v2/zoeken")
    def list(self, _url_path: str, *, params: ZoekenQuery):
        return (
            self.http_client.get(_url_path, params=as_kvk_params(params)),
            Resultaat,
        )
