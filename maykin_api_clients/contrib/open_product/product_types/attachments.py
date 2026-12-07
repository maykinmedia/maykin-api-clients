from uuid import UUID

from maykin_api_clients.core import BaseSchemaStruct


class BaseBestand(BaseSchemaStruct):
    uuid: UUID
    bestand: str


class Bestand(BaseBestand):
    producttype_uuid: UUID
