from maykin_api_clients.core import operation

from ..common import KvKResource, Vestiging, as_kvk_params
from .parameters import VestigingsprofielParams


class VestigingsprofielResource(KvKResource):
    @operation("v1/vestigingsprofielen/{vestigingsnummer}")
    def retrieve(
        self,
        _url_path: str,
        *,
        vestigingsnummer: str,  # 12 digits
        params: VestigingsprofielParams | None = None,
    ):
        return (
            self.http_client.get(_url_path, params=as_kvk_params(params)),
            Vestiging,
        )
