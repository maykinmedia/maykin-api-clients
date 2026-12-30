.. _reference_resources:

=========
Resources
=========

The API resources define the translation between data received from or sent to various
API operations and the Python domain. The :ref:`design philosophy <philosophy>` aims
for a batteries-included approach, but limits this to functionality that's actually used
in at least one project, which is a bit of a paradox.

There are a couple of strategies to offer more flexibility to projects that use the
API clients whose requirements aren't met by this library out of the box. There are some
possible situations that are likely to require this flexibility.

**The shipped classes/structs for the data required are incomplete**

Because of the "define only what's used" guideline, you will find yourself in feature
development situations where the existing client does not yet expose what you need from
the API for the new feature. In this situation, the end goal would be that these
additional attributes end up in a new release of the library.

However, while you're iterating and developing your feature in your project, the
overhead of new library releases is not ideal. In this situation, you can use your own
subclasses (or even completely different classes) to extend or replace the existing
classes. Once the result is satisfactory, you can then contribute those extensions back
into the library.

**An API vendor is misbehaving**

The opposite situation can happen too - where the shipped classes define attributes that
your project does not need, but these may cause problems when talking to APIs that don't
100% follow the documented API specification - or it could be that the class definitions
themselves are bugged. Think of attributes that are not optional, but are omitted from
the response data, or something that should be a ``UUID`` but ends up being a string
that can't be decoded into a valid UUID.

In those situations it can be beneficial to use a custom data type which is a subset of
what the library offers, scoped to only the parts you need, possibly having overrides
that increase compatibility between vendors implementing a particular API.

Overriding the output type at call-time
=======================================

At any time, the operation resource's output type can be overriden where the operation
is being invoked. This is the finest level of overrides you can apply, and the most
invasive in your code base since the overrides are woven into your "business logic"
code.

Using the ``ToDoClient`` from :ref:`reference_defining_clients` as an example, this
looks like:

.. code-block:: python

    from collections.abc import MutableSequence
    from typing import assert_type

    from maykin_api_clients.core import BaseSchemaStruct


    class ToDoOverride(BaseSchemaStruct, rename="camel"):
        # omits the `id`
        name: str
        completed_on: datetime | None = None  # adds a default, making the attribute optional


    # in application code
    todos = client.ToDo.list.returning(MutableSequence[ToDoOverride])()
    assert_type(todos, MutableSequence[ToDoOverride])

The output type doesn't have to be a class. Any type expression is accepted, including
unions and type aliases:

.. code-block:: python

    type MaybeToDo = ToDoOverride | None

    todo = client.ToDo.retrieve.returning(MaybeToDo)(id=1)
    assert_type(todo, ToDoOverride | None)

An operation can declare a type alias as its output shape too, e.g.
``@operation("todos/{id}", returns=MaybeToDo)``.


**Advantages**

* The library always provides this escape hatch and requires no upfront effort to
  support it.
* Allows tailoring the decoding to only the data that's necessary.
* Works well with type checkers and IDE integration.

**Drawbacks**

* Customization happens at call-time, so it's hard to keep an overview.
* Can require larger amounts of boilerplate, especially with generic containers (e.g.
  wrapping in the pagination response types).

Configuring API clients with alternative output types
=====================================================

Another approach to call-time customization is to override the client definition in
your codebase and "configure" it with custom classes to use for the output data. This
requires support for them to be defined upfront in the clients shipped in this library.

This pattern requires generic type arguments for proper type checker and IDE support.
The resource is generic over the struct, and the operations use the type parameter in
their output type. The resource instance gives the type parameter its value at runtime:

.. code-block:: python
    :linenos:
    :emphasize-lines: 8,10,12-19,21,25,29

    from collections.abc import Sequence
    from typing import Generic, overload

    from maykin_api_clients.core import BaseResource, TypeParam, as_json, operation
    from typing_extensions import TypeVar


    ToDoType = TypeVar("ToDoType", default=ToDo, covariant=True)

    class ToDoResource(BaseResource["ToDoClient"], Generic[ToDoType]):

        @overload
        def __init__(self: ToDoResource[ToDo]) -> None: ...

        @overload
        def __init__(self, todo: type[ToDoType]) -> None: ...

        def __init__(self, todo: type[object] = ToDo) -> None:
            self.bind_type_params(ToDoType=todo)

        @operation("todos", returns=Sequence[ToDoType])
        def list(self, _url_path: str, *):
            return self.http_client.get(_url_path)

        @operation("todos/{id}", returns=TypeParam[ToDoType])
        def retrieve(self, _url_path: str, *, id: int):
            return self.http_client.get(_url_path)

        @operation("todos", returns=TypeParam[ToDoType])
        def create(self, _url_path: str, *, payload: CreateToDo):
            return self.http_client.post(_url_path, json=as_json(payload))

A few details matter for type checkers:

* :meth:`~maykin_api_clients.core.BaseResource.bind_type_params` maps the name of the
  type parameter to its runtime value. Unbound type parameters fall back to their
  default.
* A bare type parameter as output type is wrapped in
  :class:`~maykin_api_clients.core.TypeParam`, because pyright doesn't specialize it
  otherwise. Type parameters nested in a type expression, like ``Sequence[ToDoType]``,
  don't need it.
* The type parameter is covariant, so that a client subclass can override the resource
  with a subtype. For the same reason, resources are read-only on client instances.
* The overloads on ``__init__`` let type checkers infer ``ToDoResource[ToDo]`` without
  an argument. ty rejects ``todo: type[ToDoType] = ToDo``, since ``ToDo`` isn't valid
  for every ``ToDoType``.
* Generic output types must be covariant too, e.g. ``Sequence`` rather than ``list``,
  or a frozen struct.


Usage (e.g. in your project):

.. code-block:: python
    :linenos:
    :emphasize-lines: 8,13

    from collections.abc import MutableSequence
    from typing import assert_type

    from maykin_api_clients.core import BaseSchemaStruct
    from maykin_api_clients.contrib.todo import ToDo, ToDoClient, ToDoResource


    class ToDoOverride(ToDo):
        completed_on: datetime | None = None  # adds a default, making the attribute optional


    class CustomClient(ToDoClient):
        ToDo = TodoResource(todo=ToDoOverride)


    with CustomClient(...) as client:
        todos = client.ToDo.list()

        assert_type(todos, Sequence[ToDoOverride])


**Advantages**

* Overrides tend to be in a central location.
* Very flexible since you can completely replace output types.
* Works well with type checkers and IDE integration.
* Allows tailoring the decoding to only the data that's necessary.
* Composes well with the per-call site overrides.

**Drawbacks**

* The resources must implement the base mechanism to be able to customize the output
  type.
* For resources with many operations and many different relevant input/output types,
  there will be a lot of verbose typing-related boilerplate.
