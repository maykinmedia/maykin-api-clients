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
    Like msgspec's ``rename="camel"``, but keeps the ``__`` of lookups such as
    ``rol__betrokkene_identificatie__medewerker__identificatie``.
    """
    segments = []
    for segment in name.split("__"):
        first, *rest = segment.split("_")
        segments.append(first + "".join(part.capitalize() for part in rest))
    return "__".join(segments)


class ZGWSchemaStruct(BaseSchemaStruct, rename=_to_camel):
    """
    Base class for every struct of the ZGW APIs, which use camel case.

    Subclasses inherit the ``rename``.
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
    Get the ``uuid`` out of a resource URL the API returned, e.g. ``zaak.zaaktype``,
    to pass to the resource's ``retrieve``.
    """
    relative = client.to_relative_url(url)
    values = PathTemplate(path).match(relative)
    if values is None:
        raise ValueError(f"{url!r} doesn't match {path!r}")
    return UUID(values["uuid"])
