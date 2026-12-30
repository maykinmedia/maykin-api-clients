"""
Provide declarative, statically typed API operations boilerplate.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable, Mapping, Sequence
from contextlib import contextmanager
from functools import update_wrapper
from typing import (
    TYPE_CHECKING,
    Concatenate,
    Final,
    Self,
    TypeVar,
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
from typing_extensions import NoDefault, TypeForm
from urllib3.exceptions import MaxRetryError, ReadTimeoutError

from .error_handling import ErrorClassesConfiguration, resolve_error_class_for_status
from .exceptions import (
    CallerError,
    ClientDecodeError,
    ClientIOError,
    ClientTimeoutError,
)
from .resources import BaseResource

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
            return msgspec.convert(None, type=into)
        except msgspec.DecodeError as exc:  # also catches msgspec.ValidationError
            raise ClientDecodeError(
                "Response JSON could not be decoded", response=response, error=exc
            ) from exc

    try:
        return msgspec.json.decode(response.content, type=into)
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


class TypeParam[T]:
    """
    Use a type parameter of the resource as the output shape of an operation.

    Resources that let API dialects replace a struct are generic over it. Pass the type
    parameter wrapped in ``TypeParam`` to :class:`operation`, and the resource instance
    supplies its value at runtime, see :meth:`BaseResource.bind_type_params`:

    .. code-block:: python

        TD = TypeVar("TD", default=ToDo, covariant=True)

        class TodoResource(BaseResource["APIClient"], Generic[TD]):
            def __init__(self, todo: type[object] = ToDo) -> None:
                # add overloads for type checkers, see the resources documentation
                self.bind_type_params(TD=todo)

            @operation("todos/{uuid}", returns=TypeParam[TD])
            def retrieve(self, _url_path: str, /, *, uuid: UUID):
                return self.http_client.get(_url_path)

    Type parameters nested in a generic output shape, like ``Sequence[TD]``, don't need
    the wrapper. It only exists because pyright doesn't specialize a bare type parameter
    passed as a value when the operation is accessed through a resource instance.
    """


def resolve_type_params[T](
    shape: OutputShape[T] | type[TypeParam[T]], type_args: Mapping[str, object]
) -> OutputShape[T]:
    """
    Replace the type parameters in an output shape with their values in ``type_args``.

    Unbound type parameters fall back to their default, e.g. ``ToDo`` for
    ``TypeVar("TD", default=ToDo)``. The values specialize ``T`` the same way the type
    checker does when the operation is accessed through the resource.
    """
    resolved = _resolve(shape, type_args)
    return resolved  # pyright: ignore[reportReturnType]  # ty: ignore[invalid-type-form]


def _resolve(shape: object, type_args: Mapping[str, object]) -> object:
    if getattr(shape, "__origin__", None) is TypeParam:
        (shape,) = shape.__args__  # pyright: ignore[reportAttributeAccessIssue]  # ty: ignore[missing-attribute]
    if isinstance(shape, TypeVar):
        if shape.__name__ in type_args:
            return type_args[shape.__name__]
        if (default := getattr(shape, "__default__", NoDefault)) is not NoDefault:
            return default
        raise TypeError(
            f"Type parameter {shape.__name__} has no value - pass it to "
            "BaseResource.bind_type_params."
        )
    if parameters := getattr(shape, "__parameters__", ()):
        # a generic alias like Sequence[TD] or TD | None
        args = tuple(_resolve(param, type_args) for param in parameters)
        return shape[args]  # pyright: ignore[reportIndexIssue]  # ty: ignore[not-subscriptable]
    return shape


class Operation[T, **P]:
    """
    An operation bound to a resource.

    Calling it makes the HTTP call and processes the response into ``T``.
    """

    def __init__(
        self,
        f: Callable[P, Response],
        returns: OutputShape[T],
        error_classes: Sequence[ErrorClassesConfiguration],
    ) -> None:
        # Final, so that T is covariant: an operation returning a subclass of ToDo can
        # stand in for one returning ToDo
        self.f: Final = f
        self.returns: Final = returns
        self.error_classes: Final = error_classes
        # don't copy the wrapped ape_pie._Endpoint.__dict__ into our own - it contains a
        # lot of internal state and would mess with self.__signature__ too, which is
        # used by introspection tooling
        update_wrapper(self, f, updated=())

    @catch_and_reraise_non_http_errors()
    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> T:
        response = self.f(*args, **kwargs)
        return process_response(
            response, into=self.returns, error_classes=self.error_classes
        )

    def returning[R](self, returns: OutputShape[R]) -> Operation[R, P]:
        """
        Derive the same operation, but processing the response into ``returns``.

        .. code-block:: python

            todo = client.ToDo.retrieve.returning(CustomToDo)(uuid=...)
        """
        return Operation(self.f, returns=returns, error_classes=self.error_classes)


class _OperationMethod[S: BaseResource, **P, T]:
    """
    Descriptor binding an :func:`operation` to the resource it's accessed through.
    """

    _name: str = ""
    _error_class_overrides: ErrorClassesConfiguration

    def __init__(
        self,
        e: EndpointMethod[S, P, Response],
        returns: OutputShape[T] | type[TypeParam[T]],
        error_classes: ErrorClassesConfiguration | None = None,
    ) -> None:
        self.e = e
        self.returns = returns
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

        # fill in the type parameters of the resource, e.g. the struct of a dialect
        returns = resolve_type_params(self.returns, resource.type_args)
        operation = Operation(
            self.e.__get__(resource, owner),
            returns=returns,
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


class operation[T]:
    """
    Mark a resource method as a JSON API operation on the endpoint ``path``.

    The path is formatted from the method's arguments, like
    :class:`ape_pie.decorators.endpoint`, and passed as the first argument after
    ``self``. The method makes the HTTP call and returns the response. Calling the
    operation processes the response into ``returns``. Use ``.returning(OtherStruct)``
    to process it into another struct for a single call.

    .. code-block:: python

        class TodoResource(BaseResource["APIClient"]):
            @operation("todos/{uuid}", returns=ToDo)
            def retrieve(self, _url_path: str, /, *, uuid: UUID):
                return self.http_client.get(_url_path)

    :param path: the relative path to the client base URL. It's a format string that
      accepts path parameters in curly braces, e.g. ``my/path/{parameter}``. The method
      being decorated must declare the path parameters as keyword arguments.
    :param returns: the shape to process the response into: a struct, or a type
      expression like ``Sequence[ToDo]`` or a type alias. The type checker infers the
      result of the operation from it. Wrap a type parameter of the resource in
      :class:`TypeParam` to let the resource instance decide the shape.
    :param error_classes: optional override of the client error classes configuration,
      allowing specific error types/response shapes to be handled for a single
      operation. If a status code is not found in the operation overrides, it will fall
      back to the client-level configuration.

      Overrides always have higher priority than the client-level configuration,
      including the ``4xx`` and ``5xx`` category mappings. For example, if the client
      has a mapping for ``403``, but the operation override specifies ``4xx`` without
      also specifying ``403``, then the ``4xx`` error class from the operation is used.
    """

    @overload
    def __init__(
        self,
        path: str,
        *,
        returns: type[TypeParam[T]],
        error_classes: ErrorClassesConfiguration | None = None,
    ) -> None: ...

    @overload
    def __init__(
        self,
        path: str,
        *,
        returns: OutputShape[T],
        error_classes: ErrorClassesConfiguration | None = None,
    ) -> None: ...

    def __init__(
        self,
        path: str,
        *,
        returns: OutputShape[T] | type[TypeParam[T]],
        error_classes: ErrorClassesConfiguration | None = None,
    ) -> None:
        self._endpoint = endpoint(path)
        self._returns = returns
        self._error_classes = error_classes

    def __call__[S: BaseResource, **P](
        self,
        f: Callable[Concatenate[S, URLPath, P], Response],
        /,
    ) -> _OperationMethod[S, P, T]:
        if __debug__:
            _check_signature(f)
        return _OperationMethod(
            self._endpoint(f), returns=self._returns, error_classes=self._error_classes
        )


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
    return msgspec.to_builtins(payload)
