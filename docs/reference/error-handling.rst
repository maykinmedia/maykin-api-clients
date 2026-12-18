.. _reference_error_handling:

==============
Error handling
==============

When you're calling APIs over HTTP, you will inevitably encounter some of many failure
modes. Some may be caused by yourself, others will be completely outside of your
control.

We identify roughly three categories of errors.

Semantic errors
    These are error responses returned by the API that have an associated meaning. Often
    you can find more details in the response body. They're modelled with
    :class:`maykin_api_clients.core.ClientHTTPResponseError`.

IO-related errors
    Factors being the program's control can cause errors too, such as expired TLS
    certificates, misbehaving DNS, APIs exceeding timeouts... They're modelled with
    :class:`maykin_api_clients.core.ClientIOError`.

Bugs / configuration errors
    Programmer mistakes such as accepting invalid header names or values, URL paths or
    broken configuration that's fed into the API clients can trigger errors that are
    categorized as "programming errors". These are represented by
    :class:`maykin_api_clients.core.ProgrammerError`.

There are two two distinct perspectives for error handling:

1. You're developing a client for an API. To provide the best possible experience to the
   users of this client, you set up a translation layer for the possible error responses
   returned by the API. We classify these as *semantic errors*. See
   :ref:`reference_error_handling_client_author`.

2. You're using a client (that someone else or yourself) implemented which is
   distributed in this package. While making HTTP requests, you may encounter *semantic
   errors*, which the client author provided an abstraction for, but you may also
   encounter *IO-related errors*, such as TLS-verification issues, DNS problems... See
   :ref:`reference_error_handling_client_user`.

.. _reference_error_handling_client_author:

As a client author
==================

.. tip:: If you're not familiar yet with :ref:`reference_defining_clients`, read that
   first.

As a client author, you should enable client users to handle the semantic errors so they
have an excellent developer experience and can rely on type safety from the type
checker.

There's not much you can do about IO-related errors or programming errors - the latter
should be prevented by following the conventions and having a good test suite.

Defining error shapes
---------------------

Most APIs have a consistent way of modelling error response body shapes. For example,
a generic error could look like:

.. code-block:: json

    {
        "type": "PermissionDenied",
        "code": "forbidden",
        "title": "Access denied",
        "status": 403,
        "detail": "Access denied, insufficient permissions",
        "instance": "urn:uuid:37202003-226a-49a8-8779-6bd2dd0a331e"
    }

While validation errors are returned as:

.. code-block:: json

    {
        "type": "ValidationError",
        "code": "invalid",
        "title": "Bad request",
        "status": 400,
        "detail": "The submitted data is not valid",
        "instance": "urn:uuid:be9398b3-0767-4f92-af79-120defd15c4c",
        "invalidParams": [
            {
                "name": "someAttribute",
                "code": "blank",
                "reason": "The field may not be empty."
            }
        ]
    }

The client author should model these as structs, just like "happy flow" response body
structs:

.. code-block:: python

    from maykin_api_clients.core import BaseSchemaStruct


    class GenericErrorShape(BaseSchemaStruct, rename="camel"):
        type: str
        code: str
        title: str
        status: Annotated[int, msgspec.Meta(gt=399, lt=600)]
        detail: str
        instance: str


    class InvalidParam(BaseSchemaStruct, rename="camel"):
        name: str
        code: str
        reason: str


    class ValidationErrorShape(GenericErrorShape):
        invalid_params: Sequence[InvalidParam]


You can then use these shapes for the custom, API-specific error classes:

.. code-block:: python

    from maykin_api_clients.core import ClientHTTPResponseError


    class AuthenticationFailed(ClientHTTPResponseError[GenericErrorShape]):
        """
        Error class for HTTP 401 errors.
        """


    class PermissionDenied(ClientHTTPResponseError[GenericErrorShape]):
        """
        Error class for HTTP 403 errors.
        """


    class NotFound(ClientHTTPResponseError[GenericErrorShape]):
        """
        Error class for HTTP 404 errors.
        """


    class ValidationError(ClientHTTPResponseError[ValidationErrorShape]):
        """
        Error class for HTTP 400 errors.
        """


The type arguments are used for response decoding and communicate the response shape to
the client user in their editor/LSP/type checker.

Conventions
-----------

* Name error classes by status code. Use the same names like the `drf exceptions`_ when
  possible.

* Export the error classes in the public API

  The custom error classes you defined (for semantic errors) should be exported in the
  public API of the client so that client users/projects can easily import them and catch
  them. Example usage:

  .. code-block:: python

      from maykin_api_clients.contrib.some_client import PermissionDenied

      ...

      try:
          my_client.SomeResource.retrieve(id=123)
      except PermissionDenied as exc:
          error_ref = None
          if (response_data := exc.response_data) is not None:
              error_ref = response_data.instance
          audit_logger.warning(
              "unauthorized_object_access_attempted",
              user=request.user,
              error_ref=error_ref,
              exc_info=exc,
          )

      ...


.. _drf exceptions: https://github.com/encode/django-rest-framework/blob/657e4afe1083eff831f62c9f6454cfaeccc9255d/rest_framework/exceptions.py#L170

Using the custom error classes
------------------------------

The custom error classes need to be configured before they're actually used. This can be
configured on the client class as a whole, and per-operation overrides are possible for
when the API is not 100% consistent in its error response output.

.. note:: The core of maykin-api-clients processes your configuration and will ensure
   the error response bodies are decoded according to your shape definitions. It also
   takes care of tracking the necessary low-level metadata for advanced debugging.

   Error response body decoding *may* fail for a number of reasons: bugs in your error
   shape, bugs in the API where the documentation doesn't match what's actually emitted,
   non-API endpoints/proxies responding with errors in HTML or plain text rather than
   JSON... The core of the library handles this transparently and the configured error
   class *will* be the exception type that's raised. However, it's possible the response
   data is not available due to decoding errors.

Client-wide configuration
~~~~~~~~~~~~~~~~~~~~~~~~~

The client classes support a class variable that maps the error response status code to
the exception class to use for it:

.. code-block:: python

    from maykin_api_clients.core import BaseClient


    class MyClient(BaseClient):
        ERROR_CLASSES: ClassVar = {
            401: AuthenticationFailed,
            403: PermissionDenied,
            404: NotFound,
            "4xx": ClientHTTPResponseError,
            # "5xx": ClientHTTPResponseError,
        }

This configuration is used by all operations. When an error response is received, the
core operation will:

1. Check if there's a specific exception class configured for that status code. If there
   is, it will be used.
2. If there's no explicit status code, the range (``"4xx"`` or ``"5xx"``) will be looked
   up. If it's configured, that error class is used.
3. If no match is found, a bare :class:`maykin_api_clients.core.ClientHTTPResponseError`
   is used.

Response bodies are decoded if there's a generic type argument provided - for example
the 401, 403 and 404 will have their ``error.response_data`` property populated (barring
any decoding failures).

Bare :class:`maykin_api_clients.core.ClientHTTPResponseError` can be used, but the
``response_data`` will be ``None``, so this is not very useful and should be avoid.


Operation-specific overrides
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The :class:`maykin_api_clients.core.operation` decorator takes an optional
``error_classes`` argument that allows overrides for a specific operation:

.. code-block:: python

    class Custom404Shape(BaseSchemaStruct):
        message: str


    class MyResourceNotFound(ClientHTTPResponseError[Custom404Shape]):
        pass


    class MyResource(BaseResource):

        @operation("my-resource/{id}", error_classes={404: MyResourceNotFound})
        def retrieve(self, _url_path: str, *, id: int):
            return (
                self.http_client.get(_url_path),
                MyStruct,
            )


When accessing my resource results in a 404, the response body would be decoded with
the ``Custom404Shape`` struct rather than the ``GenericErrorShape`` struct from earlier.

Other status codes are handled with the client-level configuration.

.. tip:: The most specific match still wins - so if the client defines an error class
   for 404 and the operation overrides the ``"4xx"`` class, the client-level
   configuration will be used.

.. _reference_error_handling_client_user:

As a client user
================


Debugging errors
----------------


Reference
=========

Exceptions
----------

.. autoclass:: maykin_api_clients.core.ClientError
    :members:

.. autoclass:: maykin_api_clients.core.ClientDecodeError
    :members:

.. autoclass:: maykin_api_clients.core.ClientHTTPResponseError
    :members:

.. autoclass:: maykin_api_clients.core.ClientIOError
    :members:

.. autoclass:: maykin_api_clients.core.ProgrammerError
    :members:

Types
-----

.. autotype:: maykin_api_clients.core.error_handling.ErrorCode

.. autotype:: maykin_api_clients.core.error_handling.ErrorClassesConfiguration
