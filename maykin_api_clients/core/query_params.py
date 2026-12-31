"""
Strongly typed, flat query parameters.

Query parameters are modelled as structs inheriting from :class:`BaseQueryParams`, and
serialized with :func:`as_params` into the ``(name, value)`` pairs that :mod:`requests`
accepts for its ``params`` argument.
"""

from __future__ import annotations

from collections import abc
from collections.abc import Collection, Iterator, Mapping, Sequence
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from types import UnionType
from typing import (
    Annotated,
    Literal,
    NamedTuple,
    TypeAliasType,
    TypeGuard,
    Union,
    get_args,
    get_origin,
    overload,
)
from uuid import UUID

import msgspec

from .structs import BaseSchemaStruct, SchemaStructMeta, UnsetType
from .transforms import enc_hook

__all__ = ["ArrayStyle", "BaseQueryParams", "QueryParams", "as_params"]


class ArrayStyle(Enum):
    """
    Available serialization styles for "sequence" query parameter values.

    Query parameters commonly support non-scalar values, e.g. lists/arrays. We use the
    term "sequence" because it describes ordered collections, and servers may assign
    meaning to the order in which those values are received from the client.

    Sequences need to be serialized into the query string to transport them over HTTP.
    There are a number of styles *how* this serialization is done. The enum members
    describe each supported style. For reference, see the OpenAPI query parameters
    serialization reference: https://swagger.io/docs/specification/v3_0/serialization/#query-parameters

    .. note:: Object styles (``deepObject``) are deliberately not supported (yet), until
       we encounter real world cases.
    """

    REPEAT = "repeat"
    """
    Repeat the parameter for every value: ``?a=1&a=2``.

    OpenAPI ``style: form, explode: true`` (the OpenAPI default).
    """

    COMMA = ","
    """
    Comma separated values: ``?a=1,2``.

    OpenAPI ``style: form, explode: false``.
    """

    SPACE = " "
    """
    Space separated values: ``?a=1%202``.

    OpenAPI ``style: spaceDelimited, explode: false``.
    """

    PIPE = "|"
    """
    Pipe separated values: ``?a=1|2``.

    OpenAPI ``style: pipeDelimited, explode: false``.
    """


type ScalarQueryParamValue = (
    str | int | float | bool | date | datetime | UUID | Decimal | Enum
)
"""
Types that must be supported for scalar query parameter values.

These must be serializable to a string representation to send over the wire.
"""

_COLLECTION_TYPES: Collection[type[Sequence]] = (list, tuple, abc.Sequence)
"""
Container types for scalars that support query parameter serialization.

The order in which values are supplied may be relevant for the server, so only ordered
collections are accepted. If this (over time) turns out to cause developer friction, we
can reconsider to also include unordered collections.
"""


class _FieldSerializationStrategy(NamedTuple):
    """
    Store configuration for how a particular query parameter field will be serialized.
    """

    name: str
    """
    Name of the query parameter, as defined in our own query parameter definitions.
    """
    encode_name: str
    """
    Encoded name of the query parameter, as expected by the API.
    """
    array_style: ArrayStyle
    """
    Multi-value serialization schema when the value is a sequence of scalars.
    """


def _is_allowed(annotation: object, *, in_collection: bool = False) -> bool:
    """
    Check that the annotation describes a scalar or a flat collection of scalars.

    Query params are only encoded, never decoded, so the annotations are checked here
    rather than with :mod:`msgspec.inspect`. That would also enforce the restrictions
    msgspec has for decoding, like rejecting ``str | UUID`` unions as ambiguous.
    """
    if isinstance(annotation, TypeAliasType):
        return _is_allowed(annotation.__value__, in_collection=in_collection)

    # unset may only appear at the top-level, not inside collections
    if annotation is UnsetType:
        return not in_collection

    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin is None:
        return isinstance(annotation, type) and issubclass(
            annotation, ScalarQueryParamValue.__value__
        )
    elif origin is Annotated:
        return _is_allowed(args[0], in_collection=in_collection)
    elif origin is Union or origin is UnionType:
        return all(_is_allowed(arg, in_collection=in_collection) for arg in args)
    elif origin is Literal:
        # literal only supports int, str, bytes, bool, enum, None. ScalarQueryParamValue
        # supports more, but the unsupported types are already rejected by the type
        # checker. See PEP 586
        return all(isinstance(value, ScalarQueryParamValue.__value__) for value in args)
    elif origin in _COLLECTION_TYPES and not in_collection:
        if origin is tuple:
            # only variadic tuples, like ``tuple[str, ...]``
            if len(args) != 2 or args[1] is not Ellipsis:
                return False
            args = args[:1]
        return len(args) == 1 and _is_allowed(args[0], in_collection=True)
    else:
        return False


def _iter_annotated_metadata(annotation: object) -> Iterator[object]:
    """
    Yield the ``Annotated`` metadata found anywhere in (unions of) the annotation.
    """
    if isinstance(annotation, TypeAliasType):
        yield from _iter_annotated_metadata(annotation.__value__)
        return

    origin = get_origin(annotation)
    if origin is Annotated:
        base, *metadata = get_args(annotation)
        yield from metadata
        yield from _iter_annotated_metadata(base)
    elif origin is Union or origin is UnionType:
        for arg in get_args(annotation):
            yield from _iter_annotated_metadata(arg)


def _build_query_serialization_strategy(
    cls: type[BaseQueryParams],
) -> Sequence[_FieldSerializationStrategy]:
    """
    Introspect the declared query params and build a serialization strategy for them.

    The strategy is a sequence of field-level serialization strategies, keeping the
    order of declared fields intact. It supports field-level overrides.
    """

    strategy: list[_FieldSerializationStrategy] = []
    for field in msgspec.structs.fields(cls):
        if not _is_allowed(field.type):
            raise TypeError(
                f"{cls.__module__}.{cls.__qualname__}.{field.name} has an unsupported "
                f"type for query parameters ({field.type!r}). Only scalars (str, int, "
                "float, bool, date, datetime, UUID, Decimal, enums and literals) and "
                "flat sequences of scalars are supported."
            )

        array_style = next(
            (
                meta
                for meta in _iter_annotated_metadata(field.type)
                if isinstance(meta, ArrayStyle)
            ),
            cls.__array_style__,
        )
        strategy.append(
            _FieldSerializationStrategy(
                name=field.name,
                encode_name=field.encode_name,
                array_style=array_style,
            )
        )
    return tuple(strategy)


class QueryParamsMeta(SchemaStructMeta):
    """
    Configure the array style and validate query params structs.

    Takes the ``array_style`` class keyword argument. When it's omitted, the array style
    of the parent class is inherited.
    """

    __array_style__: ArrayStyle
    """
    The array style for sequence fields without their own annotation.

    Set through the ``array_style`` class keyword argument.
    """

    __query_serialization_strategy__: Sequence[_FieldSerializationStrategy]
    """
    The resolved strategy for query parameter serialization.

    The ordering of the parameters may have semantic meaning in the server, so a
    sequence datastructure is used to preserve it.
    """

    def __new__(
        cls,
        name,
        bases,
        namespace,
        *,
        array_style: ArrayStyle | None = None,
        **struct_config,
    ):
        new_cls = super().__new__(cls, name, bases, namespace, **struct_config)

        # override if provided, inherit from parent otherwise
        if array_style is not None:
            new_cls.__array_style__ = array_style

        assert _is_query_params_class(new_cls)
        new_cls.__query_serialization_strategy__ = _build_query_serialization_strategy(
            new_cls
        )

        return new_cls


def _is_query_params_class(cls: type) -> TypeGuard[type[BaseQueryParams]]:
    # ``BaseQueryParams`` itself is created by the metaclass too, so we can't check
    # with ``issubclass`` - it doesn't exist yet at that point.
    return isinstance(cls, QueryParamsMeta)


class BaseQueryParams(
    BaseSchemaStruct, metaclass=QueryParamsMeta, array_style=ArrayStyle.REPEAT
):
    """
    Base class for query parameter definitions.

    Fields must be flat: scalars, or sequences of scalars. Nested structures are
    rejected when the class is defined.

    Sequences are serialized according to the ``array_style`` class keyword argument
    (:attr:`ArrayStyle.REPEAT` by default). It's inherited, so an API base class can
    set it once. Individual fields can override it with an annotation:

    .. code-block:: python

        class ApiParams(BaseQueryParams, array_style=ArrayStyle.COMMA):
            pass


        class ListParams(ApiParams):
            uuid__in: Sequence[UUID] | UnsetType = UNSET  # ?uuid__in=a,b
            tags: Annotated[Sequence[str], ArrayStyle.REPEAT] | UnsetType = UNSET
    """


type QueryParams = Sequence[tuple[str, str]]
"""
Serialized query parameters, accepted by the ``params`` argument of :mod:`requests`.
"""


def _check_query_param_value_constraints(
    param_name: str, value: ScalarQueryParamValue | Collection[ScalarQueryParamValue]
) -> None:
    # normalize to a collection of values for the checks
    values = value if isinstance(value, Collection) else (value,)
    for item in values:
        match item:
            case datetime() if item.utcoffset() is None:
                # msgspec happily encodes them, but we favour strictness here.
                raise ValueError(
                    f"Query parameter '{param_name}' got a naive datetime "
                    f"({item}), which can't be expressed in RFC 3339. Pass a "
                    "timezone-aware datetime."
                )
            case _:
                continue


type BuiltinValueType = str | int | bool | float | Sequence
"""
The subset of types expected to come out of ``msgpsec.to_builtins``.

``to_builtins`` is typed as returning ``Any``, but in practice with our subset of value
types for query parameters, we expect the output to be restricted to this type union.

Note that the ``Sequence`` type should contain only scalar elements itself, but at
runtime ``isinstance`` does not support subscripted generic types.
"""


def _assert_builtin_value_type(value: object) -> None:
    """
    Assert the
    """
    assert isinstance(value, BuiltinValueType.__value__)


def _encode_scalar(value: BuiltinValueType) -> str:
    _assert_builtin_value_type(value)
    match value:
        case bool():
            return "true" if value else "false"
        case _:
            return str(value)


@overload
def as_params(params: None) -> None: ...
@overload
def as_params(params: BaseQueryParams) -> QueryParams: ...


def as_params(params: BaseQueryParams | None) -> QueryParams | None:
    """
    Serialize the query params to pass them to :mod:`requests` ``params`` argument.

    * fields that are ``UNSET`` are omitted, as are empty sequences
    * dates and datetimes are formatted according to RFC 3339 - datetimes must be
      timezone-aware
    * booleans are formatted as ``true`` and ``false``
    * sequences are formatted according to their :class:`ArrayStyle`

    :raises ValueError: if a datetime is naive, or if a value contains the delimiter
      of its array style.
    """
    if params is None:
        return None

    strategy = type(params).__query_serialization_strategy__
    # msgspec already serializes datetimes/UUID/Decimals... into string representations
    builtins = msgspec.to_builtins(params, enc_hook=enc_hook)
    assert isinstance(builtins, Mapping)

    result: QueryParams = []
    for field in strategy:
        # we don't support serialization of ``None`` as value, so if we get it back from
        # the ``.get``, the parameter was not specified in the query params and there
        # is nothing to serialize
        if (value := builtins.get(field.encode_name)) is None:
            continue
        _assert_builtin_value_type(value)

        # enforce constraints on the values of query params
        source_value: ScalarQueryParamValue | Collection[ScalarQueryParamValue] = (
            getattr(params, field.name)
        )
        _check_query_param_value_constraints(field.encode_name, source_value)

        # add scalar values to the params
        if isinstance(value, str) or not isinstance(value, Sequence):
            result.append((field.encode_name, _encode_scalar(value)))
            continue

        # process collections/sequences, making sure to drop empty sequences
        if not (items := [_encode_scalar(item) for item in value]):
            continue

        match field.array_style:
            case ArrayStyle.REPEAT:
                result.extend((field.encode_name, item) for item in items)
            case _:
                delimiter = field.array_style.value
                if any(delimiter in item for item in items):
                    raise ValueError(
                        f"A value for query parameter '{field.encode_name}' contains "
                        f"the delimiter {delimiter!r} and can't be serialized "
                        "unambiguously."
                    )
                result.append((field.encode_name, delimiter.join(items)))

    return result
