from maykin_api_clients.core import UNSET, UnsetType

from ..common import KvKQueryParams


class BasisprofielParams(KvKQueryParams):
    geo_data: bool | UnsetType = UNSET
