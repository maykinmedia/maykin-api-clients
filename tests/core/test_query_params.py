from collections.abc import Mapping, Sequence
from datetime import UTC, date, datetime, timedelta, timezone
from decimal import Decimal
from enum import Enum, IntEnum, StrEnum
from typing import Annotated, Literal
from uuid import UUID

import msgspec
import pytest
import requests

from maykin_api_clients.core import (
    UNSET,
    ArrayStyle,
    BaseQueryParams,
    BaseSchemaStruct,
    UnsetType,
    as_params,
)

CET = timezone(timedelta(hours=1))


class Colour(StrEnum):
    RED = "red"
    GREEN = "green"


class Mode(IntEnum):
    ON = 1
    OFF = 0


class MixedEnum(Enum):
    BOOL = True
    NUMBER = 4
    STRING = "sixseven"


class ScalarParams(BaseQueryParams):
    text: str | UnsetType = UNSET
    number: int | UnsetType = UNSET
    fraction: float | UnsetType = UNSET
    amount: Decimal | UnsetType = UNSET
    flag: bool | UnsetType = UNSET
    day: date | UnsetType = UNSET
    moment: datetime | UnsetType = UNSET
    uuid: UUID | UnsetType = UNSET
    colour: Colour | UnsetType = UNSET
    mode: Mode | UnsetType = UNSET
    mixed: MixedEnum | UnsetType = UNSET
    choice: Literal["a", "b"] | UnsetType = UNSET


class RepeatParams(BaseQueryParams):
    tags: Sequence[str] | UnsetType = UNSET


class CommaParams(BaseQueryParams, array_style=ArrayStyle.COMMA):
    tags: Sequence[str] | UnsetType = UNSET
    moments: Sequence[datetime] | UnsetType = UNSET
    flags: tuple[bool, ...] | UnsetType = UNSET


class InheritedCommaParams(CommaParams):
    uuids: Sequence[UUID] | UnsetType = UNSET
    exploded: Annotated[Sequence[str], ArrayStyle.REPEAT] | UnsetType = UNSET
    piped: Annotated[Sequence[int], ArrayStyle.PIPE] | UnsetType = UNSET
    spaced: Annotated[Sequence[str], ArrayStyle.SPACE] | UnsetType = UNSET


class RenamedParams(BaseQueryParams, rename="camel"):
    snake_case: str
    explicit_name: int = msgspec.field(name="EXPLICIT", default=4)
    optional: str | UnsetType = UNSET


def test_none_serializes_to_none():
    assert as_params(None) is None


def test_unset_fields_are_omitted():
    assert as_params(ScalarParams()) == []


def test_scalars_serialize_to_strings():
    params = ScalarParams(
        text="hello",
        number=3,
        fraction=1.5,
        amount=Decimal("10.50"),
        flag=False,
        day=date(2026, 12, 7),
        moment=datetime(2026, 12, 7, 10, 30, tzinfo=CET),
        uuid=UUID("05442685-15d4-49a6-abd9-2ed0a4bbe73e"),
        colour=Colour.GREEN,
        mode=Mode.ON,
        mixed=MixedEnum.BOOL,
        choice="b",
    )

    assert as_params(params) == [
        ("text", "hello"),
        ("number", "3"),
        ("fraction", "1.5"),
        ("amount", "10.50"),
        ("flag", "false"),
        ("day", "2026-12-07"),
        ("moment", "2026-12-07T10:30:00+01:00"),
        ("uuid", "05442685-15d4-49a6-abd9-2ed0a4bbe73e"),
        ("colour", "green"),
        ("mode", "1"),
        ("mixed", "true"),
        ("choice", "b"),
    ]


@pytest.mark.parametrize(
    "value, expected",
    [
        (Decimal("Inf"), "Infinity"),
        (Decimal("1e25"), "1E+25"),
        (Decimal("NaN"), "NaN"),
    ],
)
def test_decimal_with_odd_values_serializes_to_string(value: Decimal, expected: str):
    params = ScalarParams(amount=value)

    serialized_value = as_params(params)[0][1]

    assert serialized_value == expected


def test_small_floats_serialize_to_string():
    params = ScalarParams(fraction=0.0000000000000000000000001)

    serialized_value = as_params(params)[0][1]

    assert serialized_value == "1e-25"


@pytest.mark.parametrize(
    "value, expected",
    [
        (MixedEnum.BOOL, "true"),
        (MixedEnum.NUMBER, "4"),
        (MixedEnum.STRING, "sixseven"),
    ],
)
def test_mixed_enum_types_serialize_to_string(value: MixedEnum, expected: str):
    params = ScalarParams(mixed=value)

    serialized_value = as_params(params)[0][1]

    assert serialized_value == expected


def test_true_serializes_lowercase():
    assert as_params(ScalarParams(flag=True)) == [("flag", "true")]


def test_utc_datetime_serializes_with_z_suffix():
    params = ScalarParams(moment=datetime(2026, 12, 7, 9, 30, tzinfo=UTC))

    assert as_params(params) == [("moment", "2026-12-07T09:30:00Z")]


def test_naive_datetime_is_rejected():
    with pytest.raises(ValueError, match="naive datetime"):
        as_params(ScalarParams(moment=datetime(2026, 12, 7, 10, 30)))


def test_naive_datetime_in_sequence_is_rejected():
    params = CommaParams(
        moments=[datetime(2026, 12, 7, tzinfo=UTC), datetime(2026, 12, 7)]
    )

    with pytest.raises(ValueError, match="naive datetime"):
        as_params(params)


def test_default_array_style_repeats_the_parameter():
    assert as_params(RepeatParams(tags=["a", "b"])) == [("tags", "a"), ("tags", "b")]


def test_comma_array_style():
    params = CommaParams(
        tags=["a", "b"],
        moments=[
            datetime(2026, 12, 7, tzinfo=UTC),
            datetime(2026, 12, 8, tzinfo=CET),
        ],
        flags=(True, False),
    )

    assert as_params(params) == [
        ("tags", "a,b"),
        ("moments", "2026-12-07T00:00:00Z,2026-12-08T00:00:00+01:00"),
        ("flags", "true,false"),
    ]


def test_array_style_is_inherited_and_can_be_overridden_per_field():
    params = InheritedCommaParams(
        tags=["a", "b"],
        uuids=[
            UUID("05442685-15d4-49a6-abd9-2ed0a4bbe73e"),
            UUID("751a7742-4571-4b0e-8906-327c6d193259"),
        ],
        exploded=["c", "d"],
        piped=[1, 2],
        spaced=["e", "f"],
    )

    assert as_params(params) == [
        ("tags", "a,b"),
        (
            "uuids",
            "05442685-15d4-49a6-abd9-2ed0a4bbe73e,751a7742-4571-4b0e-8906-327c6d193259",
        ),
        ("exploded", "c"),
        ("exploded", "d"),
        ("piped", "1|2"),
        ("spaced", "e f"),
    ]


def test_empty_sequences_are_omitted():
    assert as_params(RepeatParams(tags=[])) == []
    assert as_params(CommaParams(tags=[])) == []


def test_delimiter_in_value_is_rejected():
    with pytest.raises(ValueError, match="delimiter"):
        as_params(CommaParams(tags=["a,b", "c"]))


def test_delimiter_in_value_is_allowed_when_repeating():
    assert as_params(RepeatParams(tags=["a,b"])) == [("tags", "a,b")]


def test_renames_are_respected():
    params = RenamedParams(snake_case="untouched", explicit_name=5)

    assert as_params(params) == [("snakeCase", "untouched"), ("EXPLICIT", "5")]


def test_prepared_url_encodes_values():
    params = InheritedCommaParams(
        moments=[datetime(2026, 12, 7, 10, 30, tzinfo=CET)],
        exploded=["c", "d"],
        piped=[1, 2],
        spaced=["e", "f"],
    )

    request = requests.Request(
        "GET", "https://example.com/api", params=as_params(params)
    )

    assert request.prepare().url == (
        "https://example.com/api"
        "?moments=2026-12-07T10%3A30%3A00%2B01%3A00"
        "&exploded=c&exploded=d"
        "&piped=1%7C2"
        "&spaced=e+f"
    )


class _Nested(BaseSchemaStruct):
    value: str


def test_nested_struct_is_rejected():
    with pytest.raises(TypeError, match="NestedParams.nested"):

        class NestedParams(BaseQueryParams):
            nested: _Nested | UnsetType = UNSET


def test_mapping_is_rejected():
    with pytest.raises(TypeError, match="MappingParams.mapping"):

        class MappingParams(BaseQueryParams):
            mapping: Mapping[str, str] | UnsetType = UNSET


def test_nested_sequence_is_rejected():
    with pytest.raises(TypeError, match="NestedSequenceParams.matrix"):

        class NestedSequenceParams(BaseQueryParams):
            matrix: Sequence[Sequence[str]] | UnsetType = UNSET


def test_sequence_of_structs_is_rejected():
    with pytest.raises(TypeError, match="StructSequenceParams.items"):

        class StructSequenceParams(BaseQueryParams):
            items: Sequence[_Nested] | UnsetType = UNSET


def test_none_is_rejected():
    with pytest.raises(TypeError, match="NullableParams.text"):

        class NullableParams(BaseQueryParams):
            text: str | None = None


def test_unions_that_msgspec_cannot_decode_are_allowed():
    # msgspec can't decode ``str | UUID`` (ambiguous), but query params are only encoded
    class UUIDOrStrParams(BaseQueryParams):
        uuid: str | UUID | UnsetType = UNSET

    uuid = UUID("05442685-15d4-49a6-abd9-2ed0a4bbe73e")

    assert as_params(UUIDOrStrParams(uuid=uuid)) == [("uuid", str(uuid))]
    assert as_params(UUIDOrStrParams(uuid="foo")) == [("uuid", "foo")]


def test_array_style_kwarg_overrides_inherited_style():
    class RepeatAgainParams(CommaParams, array_style=ArrayStyle.REPEAT):
        pass

    assert as_params(RepeatAgainParams(tags=["a", "b"])) == [
        ("tags", "a"),
        ("tags", "b"),
    ]
    # the parent is unaffected
    assert as_params(CommaParams(tags=["a", "b"])) == [("tags", "a,b")]


def test_misspelled_class_kwarg_is_rejected():
    with pytest.raises(TypeError, match="aray_style"):

        class TypoParams(BaseQueryParams, aray_style=ArrayStyle.COMMA):
            pass
