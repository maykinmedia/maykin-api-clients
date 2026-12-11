from collections.abc import Sequence

from maykin_api_clients.core import (
    UNSET,
    ArrayStyle,
    BaseQueryParams,
    BaseSchemaStruct,
    UnsetType,
)


class OpenProductQueryParams(BaseQueryParams, array_style=ArrayStyle.COMMA):
    """
    Base class for Open Product query parameters.

    While the default array style is comma-separated values for array values, make sure
    to check individual query parameter definitions against the API spec *and* runtime
    behaviour, as Open Product supports a mix of (primarily) CSV (the ``__range`` and
    ``__in`` filters) and repeated query parameters (e.g. ``status``, whenever it's
    backed by a choice field typically).
    """


class PaginationParams(OpenProductQueryParams):
    page: int | UnsetType = UNSET
    page_size: int | UnsetType = UNSET


class PaginatedResponseBody[T: BaseSchemaStruct](BaseSchemaStruct):
    count: int
    next: str | None
    previous: str | None
    results: Sequence[T]
