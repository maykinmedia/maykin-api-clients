import inspect
import types
from typing import ClassVar, Self, TypeGuard, TypeVar, get_args, get_origin

import msgspec
import requests

from .structs import BaseSchemaStruct
from .transforms import dec_hook


class ClientError(Exception):
    """
    Base exception class for all error raised by maykin-api-clients.
    """

    is_retriable: bool = False
    """
    Mark an exception type as suitable for automatic retries.

    HTTP 503 errors are transient in nature and thus suitable for automatic retries,
    while HTTP 400 errors typically indicate a client error that won't go away with
    blind retries.

    .. todo:: Currently unused.
    """


class ClientIOError(ClientError):
    """
    IO-related errors encountered while making requests.

    These errors typically cover generic HTTP-transport errors like DNS issues, SSL
    issues or broken streams etc. Usually downstream projects can't do much about these.

    The underlying error (specific to the HTTP transport library used) is available in
    :attr:`BaseException.__cause__`, if it's known.
    """


class ClientTimeoutError(ClientIOError):
    """
    Timeout-related errors encountered while making requests.

    The underlying error (specific to the HTTP transport library used) is available in
    :attr:`BaseException.__cause__`, if it's known.
    """


class CallerError(ClientError):
    """
    Errors encountered because of programming or configuration mistakes.

    Examples are misspelled schema's, invalid header names, invalid URLs.

    The underlying error (specific to the HTTP transport library used) is available in
    :attr:`BaseException.__cause__`, if it's known.
    """


class ClientDecodeError(ClientError):
    """
    Errors encountered when attempting to decode the response data.

    Typical response processing decodes the response JSON into a type/struct, which may
    fail if:

    * the response content cannot be decoded as JSON (e.g. because a proxy or other
      handler returned an HTML response instead)
    * the response content shape doesn't match what the struct expects, either because
      of a client bug or a server bug where runtime behaviour doesn't match documented
      behaviour

    The raw response (specific to the HTTP transport library used) and underlying error
    are tracked to facilitate debugging.
    """

    response: requests.Response
    """The underlying HTTP transport library response."""

    error: msgspec.DecodeError
    """
    The underlying (msgspec) decode error.

    This covers :class:`msgspec.ValidationError` too, which is raised when the response
    content is valid JSON, but could not be decoded into the target type.
    """

    def __init__(
        self,
        detail: str,
        response: requests.Response,
        error: msgspec.DecodeError,  # also covers msgspec.ValidationError
    ):
        super().__init__(detail)
        self.response = response
        self.error = error


class ClientHTTPResponseError[T: BaseSchemaStruct](ClientError):
    """
    Errors encountered that are produced by the API server.

    These are semantic errors that should usually be handled by the projects using the
    clients, different from the IO-errors that are HTTP-transport related or decoding
    errors because of bugs (in either client or server).

    The underlying exception (specific to the HTTP transport library used) that caused
    it is available in :attr:`BaseException.__cause__`.

    The shape of the error response body is declared through the type parameter.
    Subclasses parametrized with a concrete struct decode the response body into that
    struct, which is then available (statically typed) as :attr:`response_data`:

    .. code-block:: python

        class PermissionDenied(ClientHTTPResponseError[ErrorBody]):
            pass

        try:
            client.ToDo.retrieve(uuid=...)
        except PermissionDenied as exc:
            exc.response_data  # ErrorBody | None

    Intermediate generic subclasses are supported, provided they have a single type
    parameter that's passed on:

    .. code-block:: python

        class BaseError[T: BaseSchemaStruct](ClientHTTPResponseError[T]):
            pass
    """

    __error_shape__: ClassVar[type[BaseSchemaStruct] | None] = None
    """
    The struct to decode the error response body into.

    Derived from the type parameter at class creation - don't set it yourself. It is
    ``None`` for classes that are not (yet) parametrized with a concrete struct, in
    which case the response body is not decoded.
    """

    detail: str
    """Human-readable description of the error."""

    response: requests.Response
    """The underlying HTTP transport library response."""

    status_code: int
    """The HTTP status code of the error response."""

    decode_error: ClientDecodeError | None
    """
    The error encountered while decoding the response body, if any.

    See :attr:`has_decode_error`.
    """

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        # extract the concrete error body shape type from the class definition - note
        # that this requires some massaging/careful handling to pass type checks
        for base in types.get_original_bases(cls):
            origin = get_origin(base)
            is_response_error = inspect.isclass(origin) and issubclass(
                origin, ClientHTTPResponseError
            )
            if not is_response_error:
                continue
            args = get_args(base)
            if len(args) != 1:
                raise TypeError(
                    f"{cls.__module__}.{cls.__qualname__}: can't determine the error "
                    f"shape from {base!r}, expected exactly one type argument."
                )
            # an intermediate generic subclass passes on its own type parameter - the
            # shape is only known once a subclass of it provides a concrete struct
            if not isinstance(arg := args[0], TypeVar):
                # check it here rather than at the first error response, e.g. a string
                # forward reference can't be decoded into
                if not (inspect.isclass(arg) and issubclass(arg, BaseSchemaStruct)):
                    # XXX: this may be a non-issue on Python 3.13+, check it once we
                    # drop support for Python 3.12
                    raise TypeError(
                        f"{cls.__module__}.{cls.__qualname__}: the error shape must be "
                        f"a BaseSchemaStruct subclass, got {arg!r}."
                    )
                cls.__error_shape__ = arg
            break

    def __init__(
        self,
        detail: str,
        *,
        response: requests.Response,
        response_data: T | None = None,
        decode_error: ClientDecodeError | None = None,
    ):
        super().__init__(detail)
        self.detail = detail
        self.response = response
        self.status_code = response.status_code
        self.decode_error = decode_error
        self._response_data = response_data

    @classmethod
    def from_response(cls, response: requests.Response) -> Self:
        """
        Build the exception from an error response, decoding the response body.

        The body is decoded into an instance of :attr:`__error_shape__`, if there is
        one. When decoding fails (e.g. a proxy replied with HTML instead of the
        documented JSON), the exception is still created, without response data, so that
        callers catching this exception class still catch it. The decoding error context
        is available in :attr:`decode_error`.
        """
        detail = f"HTTP {response.status_code} error"
        if (shape := cls.__error_shape__) is None:
            return cls(detail, response=response)

        try:
            data = msgspec.json.decode(response.content, type=shape, dec_hook=dec_hook)
        # also catches msgspec.ValidationError
        except msgspec.DecodeError as exc:
            # wrap into our own layer which is part of the public API
            decode_error = ClientDecodeError(
                "Response body could not be decoded", response=response, error=exc
            )
            decode_error.__cause__ = exc
            return cls(
                f"{detail} (response body could not be decoded)",
                response=response,
                response_data=None,
                decode_error=decode_error,
            )

        if cls._is_response_data(data):
            return cls(detail, response=response, response_data=data, decode_error=None)
        # unreachable: msgspec returns an instance of ``shape`` or raises
        raise TypeError(f"Expected {shape!r}, got {type(data)!r}")  # pragma: no cover

    @classmethod
    def _is_response_data(cls, value: object) -> TypeGuard[T]:
        # TypeGuard rather than TypeIs: TypeIs is invariant, which would make ``T``
        # invariant and break assigning subclasses to
        # ``type[ClientHTTPResponseError[...]]`` in the error classes configuration.
        shape = cls.__error_shape__
        return shape is not None and isinstance(value, shape)

    @property
    def response_data(self) -> T | None:
        """
        The decoded error response body.

        ``None`` if the exception class has no error shape, or when decoding failed -
        check :attr:`has_decode_error`.

        Read-only, which keeps ``T`` covariant.
        """
        return self._response_data

    @property
    def is_http_error(self) -> bool:
        """
        Determine if the exception is raised because of an error response (4xx or 5xx).
        """
        return isinstance(self.__cause__, requests.HTTPError)

    @property
    def has_decode_error(self) -> bool:
        """
        Determine if there was a decode error during response processing.
        """
        return self.decode_error is not None
