.. _reference_data_types:

==========
Data types
==========

The data types describe the input and output shapes of operations on resources. See
:ref:`reference_defining_clients` for their typical usage.

The input and output types are typically Python classes, defined with type annotations:

.. code-block:: python

    class MyData:
        id: int
        label: str = "foo"

The exact nature of these data types are implementation details - they can be:

* msgspec :class:`msgspec.Struct` definitions
* plain Python :func:`dataclasses.dataclass` classes
* or even :class:`typing.TypedDict` definitions

As long as it's something that msgspec understands (specifically something that
:func:`msgspec.convert` understands for its ``type`` argument), maykin-api-clients can
work with it.

.. note:: Support beyond ``msgspec`` could be a future development, but has no priority
   at the moment.

While miscellaneous data type bases are supported, we do encourage building on top of
msgspec structs for code *inside* this library.


Defining input/output types
===========================

We recommend basing the data types for API operation input or output on
:class:`maykin_api_clients.core.BaseSchemaStruct`. It is based on msgspec structs and
pre-configured on only accept keyword arguments.

Usage
-----

For output types, the expected output type should be part of the operation method
implementation - see :ref:`reference_defining_clients_resource_operations`.

For input types (e.g. write operation payloads), use
:func:`maykin_api_clients.core.as_json` to serialize the data into something that can
be passed to requests' ``json`` argument.

.. todo:: Override Session.prepare_request to apply msgspec.json.encode so that
   non-primitive types are supported.

Camel case to snake case conversion
-----------------------------------

When consuming an API that uses "camelCase" as convention for property names, we
recommend defining an API-specific base class that handles the conversion to Pythonic
``snake_case``:

.. code-block::

    from maykin_api_clients.core import BaseSchemaStruct


    class BaseSchema(BaseSchemaStruct, rename="camel"):
        pass


Alternatively, if a more complex camel-case renaming scheme is used, you can also
provide a callback function. See :doc:`msgspec:structs`, under "Renaming Fields".

The ``rename`` configuration is inherited, so you can use plain subclasses for your
actual data models:

.. code-block:: python

    class ToDo(BaseSchema):
        id: int
        name: str


Handling optional fields
------------------------

maykin-api-clients exports :attr:`maykin_api_clients.core.UNSET` and
:attr:`maykin_api_clients.core.UnsetType`. Values/defaults that are ``UNSET`` will be
left out of serialization, or used as defaults when deserializing.

This works well for (optional) query parameters, for example:

.. code-block:: python

    class QueryParams(BaseSchema):
        optional_param_1: str | UnsetType = UNSET
        optional_param_2: str | UnsetType = UNSET


    my_params = QueryParams(optional_param_2="foo")

will serialize to:

.. code-block:: python

    {
        "optionalParam2": "foo",
    }

As you can see, because the params definition inherits from the camel-case rename
base schema, the keys are converted as well, and the ``optionalParam1`` is not present
at all.

The other way around will of course work too:

.. code-block:: python

    class ToDo(BaseSchema):
        id: int
        name: str
        completed_on: datetime | None = None
        author: str | UnsetType = UNSET

with a response shape of:

.. code-block:: json

    {
      "id": 4,
      "name": "Document 'unset' mechanism",
    }

will decode into an instance identical to:

.. code-block:: python

    ToDo(
        id=4,
        name="Document 'unset' mechanism",
        completed_on=None,
        author=UNSET,
    )


Typically if an API schema property is not marked as "required" in the API spec, you'll
want to set an appropriate default or ``UNSET``.

Defining query parameter types
==============================

Usage
-----

For query parameters, use :func:`maykin_api_clients.core.as_params` to serialize the
data into something that can be passed to requests' ``params`` argument. Note that query
parameter values should be strings, integers, floats or iterables thereof.

.. todo:: figure out if we should support non-primitives and make ``as_params`` encode
   these to strings. Check what requests does with a datetime, for example.

Mutually exclusive parameter combinations
-----------------------------------------

Some APIs only support particular combinations of query parameters, e.g. either:

* `identifier`, a single parameter when the identifier is known, or
* `slug` and `version`, to resolve a (set of) record(s) with a combination of parameters

One could be tempted to define the query parameters as a single class with all
parameters optional:

.. code-block:: python

    class QueryParams(BaseSchemaStruct):
        identifier: str | UnsetType = UNSET
        slug: str | UnsetType = UNSET
        version: int | UnsetType = UNSET

but this is suboptimal, since it allows invalid combinations that would raise an API
error, like using only ``slug``, or passing both ``identifier`` and ``version`` or not
passing anything at all.

In this case, it would be better to explicitly model the valid combinations:

.. code-block:: python

    class QueryParamsOption1(BaseSchemaStruct):
        identifier: str


    class QueryParamsOption2(BaseSchemaStruct):
        slug: str
        version: int


    type QueryParams = QueryParamsOption1 | QueryParamsOption2


    class Resource(BaseResource):

        @operation("some-list-endpoint")
        def list(self, _url_path: str, *, params: QueryParams):
            return (
                self.http_client.get(_url_path, params=as_params(params)),
                MySchema,
            )

which has several advantages:

* the query params are required at call-time and the type checker + runtime behaviour
  will enforce this
* the type union forces you to use one of both variants, and...
* when picking a variant, you cannot accidentally omit a required parameter
