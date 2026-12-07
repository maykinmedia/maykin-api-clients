from typing import Annotated
from uuid import UUID

import msgspec

from maykin_api_clients.core import BaseSchemaStruct


class BaseLink(BaseSchemaStruct):
    uuid: UUID
    naam: Annotated[str, msgspec.Meta(max_length=255)]
    url: Annotated[str, msgspec.Meta(max_length=200)]


class Link(BaseLink):
    producttype_uuid: UUID
