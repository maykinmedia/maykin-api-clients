from maykin_api_clients.core import BaseResource, BaseSchemaStruct, as_params, operation

from ..common import PaginatedResponseBody, PaginationParams


class ContentLabel(BaseSchemaStruct):
    naam: str


class ContentLabelResource(BaseResource):
    @operation("producttypen/api/v1/contentlabels")
    def list(self, _url_path: str, *, params: PaginationParams | None = None):
        return (
            self.http_client.get(_url_path, params=as_params(params)),
            PaginatedResponseBody[ContentLabel],
        )
