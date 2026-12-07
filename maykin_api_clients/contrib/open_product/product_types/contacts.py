from typing import Annotated
from uuid import UUID

import msgspec

from maykin_api_clients.core import UNSET, BaseSchemaStruct, UnsetType

from .organisations import Organisatie


class Contact(BaseSchemaStruct):
    uuid: UUID
    organisatie: Organisatie
    naam: Annotated[str, msgspec.Meta(max_length=255)]
    email: Annotated[str, msgspec.Meta(max_length=254)] | UnsetType = UNSET
    telefoonnummer: Annotated[str, msgspec.Meta(max_length=15)] | UnsetType = UNSET
    rol: Annotated[str, msgspec.Meta(max_length=100)] | UnsetType = UNSET
