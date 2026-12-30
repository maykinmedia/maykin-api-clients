.. _reference_defining_clients:

====================
Defining API clients
====================

Ready-to-use API clients are the selling point of Maykin's API clients library -
downstream projects only have to import them and start using them (optionally some
configuration may be desired).

These clients need to be built before you can use them. How you do that is laid out on
this page, with an example "ToDo" client.

For the "API" we assume a simple JSON API for "To-dos" with the following endpoints:

* A To-do has a string ``name``, ISO-8601 datetime ``completedOn`` (or ``null``), and an
  integer ``id``.
* ``GET /todos`` returns an unpaginated list of To-dos.
* ``POST /todos`` creates a new Todo, requiring only the ``name`` property.
* ``GET /todos/:id`` looks up a single To-do, returning all its properties.

Modelling the ``ToDo`` shape
============================

The ``ToDo`` is the shape of the data of interest - it will be returned by the list
endpoint (as a list of To-do records) and the detail endpoint (a single To-do) record
will be returned.

.. code-block:: python

    from datetime import datetime

    from maykin_api_clients.core import BaseSchemaStruct


    class ToDo(BaseSchemaStruct, rename="camel"):
        id: int
        name: str
        completed_on: datetime | None


Note that this class looks *a lot* like plain Python dataclasses!
:doc:`msgspec <msgspec:index>` takes this class and uses it to validate the incoming
data from the API while converting it into plain Python objects. The API's
``completedOn`` datetime string will be converted into a real :class:`datetime.datetime`
object. Additionally, msgspec handles the "camelCase-to-snake_case" conversion.

The convention is to name the primary resource shape without any suffix, e.g. ``ToDo``
rather than ``ToDoResponse`` or some such, as in most REST'ish APIs, each operation for
a resource will return an identically shaped resource (with the possible exception of a
pagination container). If this is not the case, you might have something like a
``ListToDo`` and a ``RetrieveToDo``.

.. note::
    The library provides building blocks, based on :class:`msgspec.Struct` classes. As a
    client developer, you are encouraged to use msgspec, but must prevent leaky
    abstractions. A downstream project using your client should not need to know whether
    msgspec is used.

Modelling the create "ToDo" shape
---------------------------------

Similarly to the read response data shape, we can already define a class for the
payload to create a To-do, which requires only a name:

.. code-block:: python

    from datetime import datetime

    from maykin_api_clients.core import BaseSchemaStruct


    class CreateToDo(BaseSchemaStruct, rename="camel"):
        name: str


.. _reference_defining_clients_resource_operations:

Defining the "To-do"-resource
=============================

maykin-api-clients is built on the principle of "client.resource.verb", meaning that the
API resources (the "useful data-holding" objects) have some intrinsic operations (like
"list", "retrieve", "create"...). This provides a uniform structure across different
API domains and usually keeps the client very close to the specification of the API it's
consuming.

To implement a resource, subclass the base resource and implement the methods for the
supported operations:

.. note:: Don't worry about the ``ToDoClient`` annotation yet, this will be explained
   in the next section.

.. code-block:: python

    from collections.abc import Sequence

    from maykin_api_clients.core import BaseResource, as_json, operation


    class ToDoResource(BaseResource["ToDoClient"]):

        @operation("todos", returns=Sequence[ToDo])
        def list(self, _url_path: str, *):
            return self.http_client.get(_url_path)

        @operation("todos/{id}", returns=ToDo)
        def retrieve(self, _url_path: str, *, id: int):
            return self.http_client.get(_url_path)

        @operation("todos", returns=ToDo)
        def create(self, _url_path: str, *, payload: CreateToDo):
            return self.http_client.post(_url_path, json=as_json(payload))


The requirements for an operation are fairly straight-forward:

* ``returns`` is the output type: a type/class understood by msgspec, or a type
  expression like ``Sequence[ToDo]`` or a type alias. The response data will be decoded
  into this type, and type checkers infer the result of calling the operation from it.
* The method makes the HTTP call and returns the response. In this case, it must be a
  :class:`requests.Response` since ``requests`` is used for the HTTP transport. This
  might change in the future.

.. note:: The output type is declared on the decorator rather than inferred from the
   method body, because not every type checker infers the return type of unannotated
   functions. Pyright does, but ty and mypy don't - with ``returns``, every type checker
   knows the result of an operation without annotating each method.

The details of what's happening here are explored in the following sub-sections. You can
skip those if you simply want to proceed with your client.

The underlying HTTP client
--------------------------

As you can see, each resource has a reference to the underlying HTTP transport via
``self.http_client``, which is guaranteed to be an :class:`ape_pie.APIClient` instance.
This client instance itself is a :class:`requests.Session` instance.

This means that you can use the publicly available ``requests`` methods.

.. note:: While we're building on top of ``requests``, there are long-term ideas
   about swapping out the HTTP transport implementation with alternative libraries.
   ``niquests`` comes to mind, but other options may also be considered. There are no
   concrete plans yet though.

The ``@operation`` decorator and ``_url_path`` argument
-------------------------------------------------------

Every operation is to be decorated with the ``@operation`` decorator, which takes a
required (relative) path argument. The path supports path parameters, provided as
format-string tokens: in ``"todos/{id}"`` there are two segments:

* ``"todos"`` - literal string.
* ``"{id}"`` - path template with ``id`` token.

The operation decorator takes care of interpolating the template from the provided
method (keyword) arguments, and injects this resulting url path as the ``_url_path``
positional argument.

This means that if the operation path specifies path parameters, the method signature
must declare those keyword arguments.

Operation methods MUST take the ``_url_path`` argument as a positional-only argument,
and the remaining arguments MUST be keyword only - this convention is enforced.

.. note:: :class:`maykin_api_clients.core.operation` wraps the :class:`ape_pie.endpoint`
   decorator, which does the heavy lifting for the URL path templating and parsing.

   These decorators do quite a lot of work!

   * Apply escaping rules in the template evaluation to mitigate injection attacks.
   * Validate that the method takes a positional argument for the resulting path.
   * Validate that the method takes (keyword) arguments for the detected path parameters.

The output type part of the return value
----------------------------------------

The second element of the operation method return value is the output type to decode
the response into.

Briefly summarized, ``response.json()`` will be taken and converted into the type that
was passed. msgspec is used for this, and this is the place where the validation of the
incoming data happens. If your class definition is wrong, or the API specification of
the API does not match the runtime behaviour, you'll get exceptions here - at the
boundary of the system.

In its simplest form, you pass a class/struct type directly, e.g. for detail endpoints.
However, various types of nesting or envelopes can be used:

* a collection of resources (e.g. for a list endpoint), which you'll typically want to
  parse as a :class:`collections.abc.Sequence`.
* a paginated response, for which you'll likely have a generic ``PaginatedResponse``
  container type, then you'd return something like: ``PaginatedResponse[ToDo]``.

Whatever you return, ``response.json()`` should fit into it (after relevant type
conversions have been performed).

See :ref:`reference_resources` for customization options and patterns.

Defining the client itself
==========================

The client is the starting point for any API interaction that the client was built for.
It's a container for the resources that are exposed, and provides the HTTP transport
library (currently this is :doc:`ape_pie <ape_pie:index>` / :mod:`requests`).

.. code-block:: python

    from ape_pie import APIClient as BaseClient


    class ToDoClient(BaseClient):
        ToDo = ToDoResource()


The ``ToDoResource`` itself binds the client instance, which allows you to call
``self.http_client.FOO`` in the resource operations. That's why the generic type
argument is passed to the resource - it specifies the exact client class that's
available allowing you to access other resources if necessary, or access other
client-specific configuration.

Because the API clients derive from :class:`ape_pie.APIClient`, they're always
compatible with :func:`zgw_consumers.client.build_client` and support the configuration
adapter pattern.

Your client class can set API-specific defaults and support additional configuration
arguments that can make prototyping/testing easier, without needing to rely on
zgw-consumers:

.. code-block:: python

    from collections.abc import MutableMapping

    from ape_pie import APIClient as BaseClient
    from ape_pie.typing import RequestKwargs


    class ToDoClient(BaseClient):
        ToDo = ToDoResource()

        def __init__(
            self,
            base_url: str,
            request_kwargs: RequestKwargs,
            token: str = "",
            **kwargs,
        ):
            if token:
                request_kwargs.setdefault("auth", TokenAuth(token=token))

            super().__init__(
                base_url=base_url,
                request_kwargs=request_kwargs,
                **kwargs
            )

            self.headers.update({
                "Accept": "application/json",
                "User-Agent": "ToDoClient/v0.1.0",
            })

The ``TokenAuth`` implementation is left as an exercise to the reader.

Client usage
============

To use the client, instantiate it and access its resources:

.. code-block:: python

    from typing import assert_type


    with ToDoClient("http://localhost:8000") as client:
        existing_todos = client.ToDo.list()
        assert_type(existing_todos, Sequence[ToDo])

        some_todo = client.ToDo.retrieve(id=4)
        assert_type(some_todo, ToDo)

        new_todo = client.ToDo.create(
            payload=CreateToDo(name="release library version")
        )
        assert_type(new_todo, ToDo)

Reference
=========

Implementing clients
--------------------

.. autoclass:: maykin_api_clients.core.BaseClient
    :members:

.. autoclass:: maykin_api_clients.core.BaseResource
    :members:

.. autoclass:: maykin_api_clients.core.operation
    :members:

.. autoclass:: maykin_api_clients.core.BaseSchemaStruct
    :members:

.. autodata:: maykin_api_clients.core.UNSET

.. autodata:: maykin_api_clients.core.UnsetType

.. autoclass:: maykin_api_clients.core.BaseQueryParams
    :members:

.. autoclass:: maykin_api_clients.core.ArrayStyle
    :members:

.. autofunction:: maykin_api_clients.core.as_json

.. autofunction:: maykin_api_clients.core.as_params

.. autotype:: maykin_api_clients.core.query_params.QueryParams

Auth support
------------

.. autoclass:: maykin_api_clients.core.TokenAuth
    :members:

.. autoclass:: maykin_api_clients.core.ZGWAuth
    :members:
