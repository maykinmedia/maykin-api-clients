from typing import Annotated
from uuid import UUID

import msgspec

from maykin_api_clients.core import UNSET, BaseSchemaStruct, UnsetType

from ..typing import PostCode


class Organisatie(BaseSchemaStruct):
    uuid: UUID
    naam: Annotated[str, msgspec.Meta(max_length=255)]
    code: Annotated[str, msgspec.Meta(max_length=255)]
    email: Annotated[str, msgspec.Meta(max_length=254)] | UnsetType = UNSET
    telefoonnummer: Annotated[str, msgspec.Meta(max_length=15)] | UnsetType = UNSET
    straat: Annotated[str, msgspec.Meta(max_length=255)] | UnsetType = UNSET
    huisnummer: Annotated[str, msgspec.Meta(max_length=10)] | UnsetType = UNSET
    postcode: PostCode | UnsetType = UNSET
    stad: Annotated[str, msgspec.Meta(max_length=255)] | UnsetType = UNSET
