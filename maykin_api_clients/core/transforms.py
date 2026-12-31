"""
Transformations shared by all msgspec encoder/decoder operations.

msgspec support encoding/decoding custom types trough the respective ``dec_hook`` and
``enc_hook`` callbacks, which we use for commonly used rich datatypes in JSON-based
APIs.
"""

from dateutil.relativedelta import relativedelta

from .durations import parse_iso8601_duration, serialize_to_iso8601_duration


def dec_hook(type_: type[object], val: object) -> object:
    """
    Hook called to transform encoded/serialized value into the desired ``type``.
    """
    if type_ is relativedelta:
        if not isinstance(val, str):
            raise TypeError(f"Expected a string, got {type(val)!r}")
        return parse_iso8601_duration(val)
    else:  # pragma: no cover
        raise TypeError(f"Can't decode {type(val)!r} into {type_!r}.")


def enc_hook(val: object) -> object:
    """
    Hook called to transform decoded/deserialized value into python primitives.
    """
    match val:
        case relativedelta():
            return serialize_to_iso8601_duration(val)
        case _:  # pragma: no cover
            raise TypeError(f"Type {type(val)} is not supported")
