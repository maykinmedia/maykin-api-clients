from collections.abc import Sequence
from typing import Literal

from typing_extensions import TypedDict

from maykin_api_clients.core import BaseSchemaStruct

from ..typing import JSONPath

type DMNClassType = Literal[
    "String",
    "Integer",
    "Double",
    "Boolean",
    "Date",
    "Long",
]


class StaticDMNMapping(BaseSchemaStruct):
    name: str
    value: str
    classType: DMNClassType


class DynamicDMNMapping(BaseSchemaStruct):
    name: str
    path: JSONPath
    classType: DMNClassType


class DMNMapping(TypedDict, extra_items=Sequence[DynamicDMNMapping]):
    static: Sequence[StaticDMNMapping]
