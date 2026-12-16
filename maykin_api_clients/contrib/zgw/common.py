from collections.abc import Sequence
from uuid import UUID

from ape_pie import APIClient, PathTemplate

from maykin_api_clients.core import (
    UNSET,
    BaseQueryParams,
    BaseSchemaStruct,
    UnsetType,
)


def _to_camel(name: str) -> str:
    """
    Apply a custom camel case transformation to the provided name.

    Like msgspec's ``rename="camel"``, but double underscores are preserved during
    transformation, e.g. ``foo__bar_baz`` becomes ``foo__barBaz``.
    """
    segments = []
    for segment in name.split("__"):
        first, *rest = segment.split("_")
        segments.append(first + "".join(part.capitalize() for part in rest))
    return "__".join(segments)


class ZGWSchemaStruct(BaseSchemaStruct, rename=_to_camel):
    """
    Base class for every struct of the ZGW APIs, which use camel case.
    """


class ZGWQueryParams(BaseQueryParams, rename=_to_camel):
    """
    Base class for the query parameters of the ZGW APIs.
    """


class PaginationParams(ZGWQueryParams):
    page: int | UnsetType = UNSET
    page_size: int | UnsetType = UNSET


class PaginatedResponseBody[T: ZGWSchemaStruct](ZGWSchemaStruct):
    count: int
    next: str | None
    previous: str | None
    results: Sequence[T]


def uuid_from_url(client: APIClient, url: str, path: str) -> UUID:
    """
    Get the ``uuid`` out of a resource URL.

    E.g. ``zaak.zaaktype``, to pass to the resource's ``retrieve``.
    """
    relative = client.to_relative_url(url)
    values = PathTemplate(path).match(relative)
    if values is None:
        raise ValueError(f"{url!r} doesn't match {path!r}")
    return UUID(values["uuid"])
