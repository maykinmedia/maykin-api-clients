"""
Provide declarative, statically typed API operations boilerplate.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable, Mapping, Sequence
from contextlib import contextmanager
from functools import update_wrapper, wraps
from typing import (
    TYPE_CHECKING,
    Concatenate,
    Self,
    overload,
)

import msgspec
from ape_pie import EndpointMethod, InvalidURLError, URLPath, endpoint
from requests import HTTPError, RequestException, Response, URLRequired
from requests.exceptions import (
    ConnectionError,
    InvalidHeader,
    InvalidSchema,
    InvalidURL,
    MissingSchema,
    StreamConsumedError,
    Timeout,
    UnrewindableBodyError,
)
from typing_extensions import TypeForm
from urllib3.exceptions import MaxRetryError, ReadTimeoutError

from .error_handling import ErrorClassesConfiguration, resolve_error_class_for_status
from .exceptions import (
    CallerError,
    ClientDecodeError,
    ClientIOError,
    ClientTimeoutError,
)
from .resources import BaseResource
from .transforms import dec_hook, enc_hook

if TYPE_CHECKING:
    from _typeshed import DataclassInstance


type OutputShape[T] = TypeForm[T] | type[T]
"""
The shape to process a response into: a class, or a type expression like a type alias.

``type[T]`` alone only accepts classes, so it rejects a union type alias such as
``type Rol = MedewerkerRol | NatuurlijkPersoonRol``. ``TypeForm[T]`` accepts any type
expression, but pyright infers ``object`` instead of ``T`` for a ``type[T]`` value
where ``T`` is a type variable, which the union with ``type[T]`` restores.
"""


def process_response[T](
    response: Response,
    into: OutputShape[T],
    error_classes: Sequence[ErrorClassesConfiguration],
) -> T:
    """
    Process the :class:`requests.Response` into structured data.

    Error responses raise the most specific exception class from ``error_classes``,
    which decodes the response body into its declared error shape.
    """
    try:
        response.raise_for_status()
    except HTTPError as exc:
        exc_cls = resolve_error_class_for_status(response.status_code, error_classes)
        raise exc_cls.from_response(response) from exc

    # response does not have content
    if response.status_code in (204, 205, 304):
        try:
            return msgspec.convert(None, type=into, dec_hook=dec_hook)
        except msgspec.DecodeError as exc:  # also catches msgspec.ValidationError
            raise ClientDecodeError(
                "Response JSON could not be decoded", response=response, error=exc
            ) from exc

    try:
        return msgspec.json.decode(response.content, type=into, dec_hook=dec_hook)
    except msgspec.DecodeError as exc:  # also catches msgspec.ValidationError
        raise ClientDecodeError(
            "Response JSON could not be decoded", response=response, error=exc
        ) from exc


@contextmanager
def catch_and_reraise_non_http_errors():
    """
    Trap requests' related exceptions and wrap in our own IO-related error.

    Client callers should not have to handle exceptions raised by requests, but instead
    catch exception types that are part of our own public API. We intercept the HTTP
    transport library exceptions (:mod:`requests` for now) and wrap them in our own
    IO-related error type when applicable.
    """
    try:
        yield
    except HTTPError:  # pragma: no cover
        # HTTP errors are semantic errors and should not be wrapped. Ideally this
        # wouldn't happen here at all, but it's possible an operation implementation
        # calls :meth:`Response.raise_for_status`.
        raise
    except (
        InvalidURL,
        InvalidURLError,
        MissingSchema,
        InvalidSchema,
        InvalidHeader,
        URLRequired,
        StreamConsumedError,
        UnrewindableBodyError,
    ) as exc:
        # these are all caller errors
        raise CallerError(str(exc)) from exc
    except Timeout as exc:
        raise ClientTimeoutError(str(exc)) from exc
    except ConnectionError as exc:
        # requests only raises ReadTimeout while waiting for the headers, without
        # retries. Otherwise the urllib3 timeout is wrapped in a ConnectionError.
        match exc.args:
            case [ReadTimeoutError() | MaxRetryError(reason=ReadTimeoutError())]:
                raise ClientTimeoutError(str(exc)) from exc
            case _:
                raise ClientIOError(str(exc)) from exc
    except RequestException as exc:
        # we treat any other requests exception as IO-related
        raise ClientIOError(str(exc)) from exc


type HttpCallFunc[T, **P] = Callable[P, tuple[Response, OutputShape[T]]]
"""
A funtion or method that returns an HTTP response and the struct to decode it into.
"""


class Operation[T, **P]:
    """
    An operation bound to a resource.

    Calling it makes the HTTP call and processes the response into ``T``.
    """

    def __init__(
        self,
        f: HttpCallFunc[T, P],
        error_classes: Sequence[ErrorClassesConfiguration],
    ) -> None:
        self.f = f
        self.error_classes = error_classes
        # don't copy the wrapped ape_pie._Endpoint.__dict__ into our own - it contains a
        # lot of internal state and would mess with self.__signature__ too, which is
        # used by introspection tooling
        update_wrapper(self, f, updated=())

    @catch_and_reraise_non_http_errors()
    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> T:
        response, output_shape = self.f(*args, **kwargs)
        return process_response(
            response, into=output_shape, error_classes=self.error_classes
        )

    def returning[R](self, returns: OutputShape[R]) -> Operation[R, P]:
        """
        Derive the same operation, but processing the response into ``returns``.

        .. code-block:: python

            todo = client.ToDo.retrieve.returning(CustomToDo)(uuid=...)
        """
        f = self.f

        @wraps(self, updated=())  # same consideration as update_wrapper in __init__
        def call_with_override(
            *args: P.args, **kwargs: P.kwargs
        ) -> tuple[Response, OutputShape[R]]:
            response, _ = f(*args, **kwargs)
            return response, returns

        return Operation(call_with_override, error_classes=self.error_classes)


class _OperationMethod[S: BaseResource, **P, T]:
    """
    Descriptor binding an :func:`operation` to the resource it's accessed through.
    """

    _name: str = ""
    _error_class_overrides: ErrorClassesConfiguration

    def __init__(
        self,
        e: EndpointMethod[S, P, tuple[Response, OutputShape[T]]],
        error_classes: ErrorClassesConfiguration | None = None,
    ) -> None:
        self.e = e
        self._error_class_overrides = error_classes or {}
        # Wrap the unbound endpoint, so the descriptor introspects like a plain
        # method (signature includes ``self``, but not ``_url_path``). Skips copying
        # __dict__, which holds the endpoint's internals.
        update_wrapper(self, e.__get__(None), updated=())

    def __set_name__(self, owner: type[S], name: str) -> None:
        self._name = name

    @overload
    def __get__(self, resource: None, owner: type[object] | None = None) -> Self: ...

    @overload
    def __get__(
        self, resource: S, owner: type[object] | None = None
    ) -> Operation[T, P]: ...

    def __get__(
        self, resource: S | None, owner: type[object] | None = None
    ) -> Self | Operation[T, P]:
        # class attribute access
        if resource is None:
            return self

        operation = Operation(
            self.e.__get__(resource, owner),
            error_classes=(
                self._error_class_overrides,
                resource.http_client.ERROR_CLASSES,
            ),
        )
        # Cache on the resource. Because this is a non-data descriptor
        # (no __set__), the resource attribute now shadows it, so later
        # accesses skip __get__ and return the same bound resource.
        resource.__dict__[self._name] = operation
        return operation

    def __call__(self, resource: S, /, *args: P.args, **kwargs: P.kwargs) -> T:
        """
        Call the operation on ``resource``, like calling a plain method on the class.

        .. code-block:: python

            TodoResource.retrieve(client.ToDo, uuid=...)
        """
        return self.__get__(resource, type(resource))(*args, **kwargs)


class operation:
    """
    Mark a resource method as a JSON API operation on the endpoint ``path``.

    The path is formatted from the method's arguments, like
    :class:`ape_pie.decorators.endpoint`, and passed as the first argument after
    ``self``. The method returns the HTTP response and the struct to decode it into.
    Calling the operation processes the response into that struct. Use
    ``.returning(OtherStruct)`` to process it into another struct for a single call.

    .. code-block:: python

        class TodoResource(BaseResource["APIClient"]):
            @operation("todos/{uuid}")
            def retrieve(self, url_path: str, /, uuid: UUID):
                return self.http_client.get(url_path), ToDo

    :param path: the relative path to the client base URL. It's a format string that
      accepts path parameters in curly braces, e.g. ``my/path/{parameter}``. The method
      being decorated must declare the path parameters as keyword arguments.
    :param error_classes: optional override of the client error classes configuration,
      allowing specific error types/response shapes to be handled for a single
      operation. If a status code is not found in the operation overrides, it will fall
      back to the client-level configuration.

      Overrides always have higher priority than the client-level configuration,
      including the ``4xx`` and ``5xx`` category mappings. For example, if the client
      has a mapping for ``403``, but the operation override specifies ``4xx`` without
      also specifying ``403``, then the ``4xx`` error class from the operation is used.
    """

    def __init__(
        self,
        path: str,
        error_classes: ErrorClassesConfiguration | None = None,
    ) -> None:
        self._endpoint = endpoint(path)
        self._error_classes = error_classes

    def __call__[S: BaseResource, **P, T](
        self,
        f: Callable[Concatenate[S, URLPath, P], tuple[Response, OutputShape[T]]],
        /,
    ) -> _OperationMethod[S, P, T]:
        if __debug__:
            _check_signature(f)
        return _OperationMethod(self._endpoint(f), error_classes=self._error_classes)


def _check_signature(method: Callable[..., object]) -> None:
    """
    Introspect the method signature and enforce conventions.

    Conventions established with the team:

    * keywords only, the only exception is the generated 'url_path' positional argument
      from :class:`ape_pie.decorators.endpoint` that's automatically injected and must
      be positional due to limitations in the typing system.
    * use the ``_url_path`` name with the underscore to signal there's something
      "special" about it. This is primarily aimed at developers looking at the source
      code to see what the expected arguments are, rather than relying on their IDE/LSP
      integration.
    * Given the context of our client with resource classes, we expect methods that take
      a 'self' argument, which they usually need to make the underlying HTTP call.
    """
    # enforce conventions
    sig = inspect.signature(method)
    params = list(sig.parameters.values())
    dotted_path = f"{method.__module__}.{method.__qualname__}"
    if len(params) <= 2:  # param 1 is self, param 2 must be the url path
        raise TypeError(f"{dotted_path} must take the '_url_path' positional argument.")

    assert params[0].name == "self"
    if params[1].name != "_url_path":
        raise TypeError(
            f"{dotted_path} must use the name '_url_path' for the formatted "
            "endpoint path (convention enforcement)."
        )

    rest = params[2:]
    if any(
        p.kind not in (inspect.Parameter.KEYWORD_ONLY, inspect.Parameter.VAR_KEYWORD)
        for p in rest
    ):
        raise TypeError(
            f"{dotted_path}'s additional arguments must be keyword only. Hint: "
            "use 'def operation(self, _url_path, *, kwarg1, kwarg2): ...'"
        )


# from requests._typing.JsonType
type JsonType = (
    None | bool | int | float | str | Sequence[JsonType] | Mapping[str, JsonType]
)


def as_json(payload: msgspec.Struct | DataclassInstance) -> JsonType:
    return msgspec.to_builtins(payload, enc_hook=enc_hook)
