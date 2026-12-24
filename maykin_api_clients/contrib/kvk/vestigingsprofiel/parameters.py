from maykin_api_clients.core import UNSET, UnsetType

from ..common import KvKQueryParams


class VestigingsprofielParams(KvKQueryParams):
    geo_data: bool | UnsetType = UNSET
