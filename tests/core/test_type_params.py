"""
Test the type parameters of generic resources, which API dialects use to replace a
struct.
"""

# The resolver tests use type parameters as runtime values outside of a generic class,
# which type checkers rightfully reject in real code.
# pyright: reportGeneralTypeIssues=false

from collections.abc import Sequence
from typing import Generic

import pytest
from typing_extensions import TypeVar

from maykin_api_clients.core import BaseClient, BaseResource, BaseSchemaStruct
from maykin_api_clients.core.operations import TypeParam, resolve_type_params


class Thing(BaseSchemaStruct):
    name: str


class SpecialThing(Thing):
    special: bool = True


T = TypeVar("T", default=Thing)
NoDefault = TypeVar("NoDefault")


@pytest.mark.parametrize(
    ("shape", "expected"),
    [
        (Thing, Thing),
        (TypeParam[T], SpecialThing),
        (T, SpecialThing),
        (Sequence[T], Sequence[SpecialThing]),
        (T | None, SpecialThing | None),
        (dict[str, Sequence[T]], dict[str, Sequence[SpecialThing]]),
    ],
)
def test_resolve_type_params(shape: object, expected: object):
    resolved = resolve_type_params(shape, {"T": SpecialThing})  # pyright: ignore[reportArgumentType]

    assert resolved == expected


def test_unbound_type_param_falls_back_to_default():
    assert resolve_type_params(TypeParam[T], {}) == Thing
    assert resolve_type_params(Sequence[T], {}) == Sequence[Thing]


def test_unbound_type_param_without_default_raises():
    with pytest.raises(TypeError, match="NoDefault"):
        resolve_type_params(TypeParam[NoDefault], {})


class ThingResource(BaseResource["Client"], Generic[T]):
    def __init__(self, thing: type[object] = Thing) -> None:
        self.bind_type_params(T=thing)


class Client(BaseClient):
    Thing = ThingResource()


def test_resources_are_read_only():
    with Client(base_url="http://localhost:8000") as client:
        resource = client.Thing

        with pytest.raises(AttributeError, match="override it in a client subclass"):
            client.Thing = ThingResource()  # pyright: ignore[reportAttributeAccessIssue]

        # the bound resource is cached per client, despite being a data descriptor
        assert client.Thing is resource
        assert resource.http_client is client


def test_bound_resources_keep_their_type_args():
    class SpecialClient(Client):
        Thing = ThingResource(thing=SpecialThing)

    with (
        Client(base_url="http://localhost:8000") as client,
        SpecialClient(base_url="http://localhost:8000") as special_client,
    ):
        assert client.Thing.type_args == {"T": Thing}
        assert special_client.Thing.type_args == {"T": SpecialThing}
