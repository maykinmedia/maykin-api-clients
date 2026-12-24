"""
Test the pluggable error handling for a client against the dummy API service.
"""

from __future__ import annotations

import socket
from types import NoneType
from typing import ClassVar, Literal, assert_type
from uuid import UUID

import pytest
import requests
from hypothesis import given, strategies as st
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from maykin_api_clients.core import (
    UNSET,
    BaseClient,
    BaseQueryParams,
    BaseResource,
    BaseSchemaStruct,
    CallerError,
    ClientHTTPResponseError,
    ClientIOError,
    ClientTimeoutError,
    UnsetType,
    as_params,
    operation,
)
from maykin_api_clients.core.error_handling import (
    ErrorClassesConfiguration,
    resolve_error_class_for_status,
)

#
# Client implementation to use for the tests
#
type ErrorStatus = Literal[400, 401, 402, 403, 404, 405, 406, 500, 501, 502, 503, 504]


class DummyStruct(BaseSchemaStruct):
    """
    A dummy struct - only used for type assertions in the client.

    The dummy API never returns non-error responses.
    """


class ErrorShape(BaseSchemaStruct, rename="camel"):
    """
    Shape of dummy service error response, when it replies with JSON.
    """

    description: str
    status_code: ErrorStatus
    ref: UUID


class TriggerErrorParams(BaseQueryParams, rename="camel"):
    as_text: bool | UnsetType = UNSET


class SomeKnownHTTPResponseError(ClientHTTPResponseError[ErrorShape]):
    pass


class PermissionDenied(SomeKnownHTTPResponseError):
    pass


class CustomErrorShape(BaseSchemaStruct, rename="camel"):
    description: str
    custom_attribute: str = "custom"


class CustomPermissionDenied(ClientHTTPResponseError[CustomErrorShape]):
    pass


class CustomKnownHTTPResponseError(ClientHTTPResponseError[CustomErrorShape]):
    pass


class ErrorResource(BaseResource["APIClient"]):
    @operation("errors/{status_code}")
    def trigger(
        self,
        _url_path: str,
        *,
        status_code: ErrorStatus,
        params: TriggerErrorParams | None = None,
    ):
        return (
            self.http_client.get(_url_path, params=as_params(params)),
            DummyStruct,
        )

    @operation(
        "errors/{status_code}",
        error_classes={
            403: CustomPermissionDenied,
            "5xx": CustomKnownHTTPResponseError,
        },
    )
    def trigger_custom(
        self,
        _url_path: str,
        *,
        status_code: ErrorStatus,
        params: TriggerErrorParams | None = None,
    ):
        return (
            self.http_client.get(_url_path, params=as_params(params)),
            DummyStruct,
        )

    @operation(
        "errors/{status_code}",
        error_classes={"4xx": CustomKnownHTTPResponseError},
    )
    def trigger_custom_category(
        self,
        _url_path: str,
        *,
        status_code: ErrorStatus,
        params: TriggerErrorParams | None = None,
    ):
        return (
            self.http_client.get(_url_path, params=as_params(params)),
            DummyStruct,
        )


class DummyResource(BaseResource["APIClient"]):
    @operation("irrelevant")
    def trigger_http_request(self, _url_path: str, **kwargs):
        return (self.http_client.get(_url_path), NoneType)


class APIClient(BaseClient):
    ERROR_CLASSES: ClassVar = {
        "4xx": SomeKnownHTTPResponseError,
        403: PermissionDenied,
        "5xx": SomeKnownHTTPResponseError,
    }

    Error = ErrorResource()
    Dummy = DummyResource()


#
# Tests - error responses returned by the server
#


@pytest.fixture(scope="session")
def api_client():
    with APIClient(base_url="http://localhost:8000") as client:
        yield client


@pytest.mark.parametrize(
    "status_code",
    [400, 401, 402, 403, 404, 405, 406, 500, 501, 502, 503, 504],
)
@pytest.mark.vcr
def test_error_response_is_caught_and_wrapped(
    api_client: APIClient, status_code: ErrorStatus
):
    # error responses (that can be parsed as JSON) should be caught in our own exception
    # wrapper
    with pytest.raises(SomeKnownHTTPResponseError) as exc_info:
        result = api_client.Error.trigger(status_code=status_code)

        assert_type(result, DummyStruct)

    exception = exc_info.value
    assert_type(exception.response_data, ErrorShape | None)
    assert isinstance(exception.response_data, ErrorShape)
    assert exception.response_data.status_code == status_code
    assert exception.is_http_error
    assert not exception.has_decode_error
    # ensure we can still access the raw underlying response
    assert isinstance(exception.__cause__, requests.HTTPError)
    assert isinstance(exception.__cause__.response, requests.Response)


@pytest.mark.parametrize(
    "status_code",
    [400, 401, 402, 403, 404, 405, 406, 500, 501, 502, 503, 504],
)
@pytest.mark.vcr
def test_error_response_is_caught_and_wrapped_even_if_not_json(
    api_client: APIClient, status_code: ErrorStatus
):
    # error responses (that can be parsed as JSON) should be caught in our own exception
    # wrapper
    with pytest.raises(SomeKnownHTTPResponseError) as exc_info:
        api_client.Error.trigger(
            status_code=status_code, params=TriggerErrorParams(as_text=True)
        )

    exception = exc_info.value
    assert exception.response_data is None
    assert exception.is_http_error
    assert exception.has_decode_error
    # ensure we can still access the raw underlying response content
    assert isinstance(exception.__cause__, requests.HTTPError)
    assert isinstance(exception.__cause__.response, requests.Response)
    assert exception.__cause__.response.text == f"Error {status_code}"


@pytest.mark.vcr
def test_error_is_json_but_decoding_fails(api_client: APIClient):
    # when the API responds with an error shape not matching the documentation, this
    # should fail with decoding errors rather than falling back to 'unknown content
    # type' handling. We pick an 'unsupported' status code here that msgspec will fail
    # on.
    with pytest.raises(SomeKnownHTTPResponseError) as exc_info:
        api_client.Error.trigger(status_code=499)  # pyright: ignore[reportArgumentType]

    exception = exc_info.value
    assert exception.response_data is None
    assert exception.is_http_error
    assert exception.has_decode_error
    assert isinstance(exception.__cause__, requests.HTTPError)
    assert isinstance(exception.__cause__.response, requests.Response)


@pytest.mark.vcr
def test_most_specific_error_class_is_raised(api_client: APIClient):
    with pytest.raises(PermissionDenied) as exc_info:
        api_client.Error.trigger(status_code=403)

    assert_type(exc_info.value.response_data, ErrorShape | None)
    assert isinstance(exc_info.value.response_data, ErrorShape)


@pytest.mark.vcr
def test_unconfigured_error_falls_back_to_base_class():
    class UnconfiguredClient(APIClient):
        ERROR_CLASSES: ClassVar = {}

    with (
        UnconfiguredClient(base_url="http://localhost:8000") as client,
        pytest.raises(ClientHTTPResponseError) as exc_info,
    ):
        client.Error.trigger(status_code=404)

    assert type(exc_info.value) is ClientHTTPResponseError
    assert exc_info.value.response_data is None
    assert exc_info.value.is_http_error
    assert not exc_info.value.has_decode_error


@pytest.mark.vcr
def test_error_shape_derived_from_type_parameter():
    class ApiError[T: BaseSchemaStruct](ClientHTTPResponseError[T]):
        pass

    class NotFound(ApiError[ErrorShape]):
        pass

    class SpecificNotFound(NotFound):
        pass

    assert ClientHTTPResponseError.__error_shape__ is None
    assert ApiError.__error_shape__ is None
    assert SomeKnownHTTPResponseError.__error_shape__ is ErrorShape
    assert NotFound.__error_shape__ is ErrorShape
    assert SpecificNotFound.__error_shape__ is ErrorShape


@pytest.mark.parametrize(
    "status_code,expected_error_cls,test_custom_attribute",
    [
        # fall back to client default
        (400, SomeKnownHTTPResponseError, False),
        (401, SomeKnownHTTPResponseError, False),
        (404, SomeKnownHTTPResponseError, False),
        # use operation-specific override
        (403, CustomPermissionDenied, True),
        (500, CustomKnownHTTPResponseError, True),
        (501, CustomKnownHTTPResponseError, True),
        (502, CustomKnownHTTPResponseError, True),
        (503, CustomKnownHTTPResponseError, True),
        (504, CustomKnownHTTPResponseError, True),
    ],
)
@pytest.mark.vcr
def test_operation_specific_overrides_are_used(
    api_client: APIClient,
    status_code: ErrorStatus,
    expected_error_cls: type[ClientHTTPResponseError],
    test_custom_attribute: bool,
):
    with pytest.raises(expected_error_cls) as exc_info:
        api_client.Error.trigger_custom(status_code=status_code)

    error = exc_info.value
    if test_custom_attribute:
        assert isinstance(error, CustomPermissionDenied | CustomKnownHTTPResponseError)
        assert error.response_data is not None
        assert error.response_data.custom_attribute == "custom"


@pytest.mark.vcr
def test_operation_specific_4xx_or_5xx_override_is_favoured_over_client_403(
    api_client: APIClient,
):
    # sanity check for test pre-condition
    assert 403 in api_client.ERROR_CLASSES

    with pytest.raises(CustomKnownHTTPResponseError):
        api_client.Error.trigger_custom_category(status_code=403)


@given(
    category=...,
    status_code=st.integers(min_value=400, max_value=599),
)
def test_multiple_mappings_first_hit_is_favoured(
    category: Literal["4xx", "5xx"],
    status_code: int,
):
    class HighPrioError(ClientHTTPResponseError):
        pass

    class LowPrioError(ClientHTTPResponseError):
        pass

    high_prio: ErrorClassesConfiguration = {category: HighPrioError}
    low_prio: ErrorClassesConfiguration = {status_code: LowPrioError}
    matches_category = f"{status_code // 100}xx" == category

    error_cls = resolve_error_class_for_status(status_code, (high_prio, low_prio))

    if matches_category:
        assert error_cls is HighPrioError
    else:
        assert error_cls is LowPrioError


@given(status_code=st.integers(min_value=400, max_value=599))
def test_multiple_mappings_match_category_from_low_prio(status_code: int):
    category = f"{status_code // 100}xx"
    assert category in ("4xx", "5xx")

    class LowPrioError(ClientHTTPResponseError):
        pass

    high_prio: ErrorClassesConfiguration = {}
    low_prio: ErrorClassesConfiguration = {category: LowPrioError}

    error_cls = resolve_error_class_for_status(status_code, (high_prio, low_prio))

    assert error_cls is LowPrioError


@given(status_code=st.integers(min_value=400, max_value=599))
def test_multiple_mappings_favour_exact_hit_from_high_prio(status_code: int):
    class HighPrioError(ClientHTTPResponseError):
        pass

    class LowPrioError(ClientHTTPResponseError):
        pass

    high_prio: ErrorClassesConfiguration = {status_code: HighPrioError}
    low_prio: ErrorClassesConfiguration = {status_code: LowPrioError}

    error_cls = resolve_error_class_for_status(status_code, (high_prio, low_prio))

    assert error_cls is HighPrioError


@given(status_code=st.integers(min_value=400, max_value=599))
def test_multiple_mappings_falls_back_to_generic_error_without_match(status_code: int):
    class HighPrioError(ClientHTTPResponseError):
        pass

    class LowPrioError(ClientHTTPResponseError):
        pass

    # configure with stuff that does not match the status code
    category = f"{status_code // 100}xx"
    high_prio: ErrorClassesConfiguration = {status_code + 1: HighPrioError}
    low_prio: ErrorClassesConfiguration = {
        # swap the category to *not* get a match
        "5xx" if category == "4xx" else "4xx": LowPrioError,
    }

    error_cls = resolve_error_class_for_status(status_code, (high_prio, low_prio))

    assert error_cls is ClientHTTPResponseError


#
# Tests - errors encountered while trying to make a request
#


# This test deliberately does not use VCR
def test_it_raises_own_library_error_for_dns_failures():
    client = APIClient(base_url="http://api.invalid:1337")
    with client, pytest.raises(ClientIOError) as exc_info:
        client.Dummy.trigger_http_request()

    error = exc_info.value
    assert error.__cause__ is not None
    assert isinstance(error.__cause__, requests.ConnectionError)


# This test deliberately does not use VCR
def test_caller_mistakes_get_raised_with_caller_error():
    # missing protocol
    client = APIClient(base_url="api.invalid:80")

    with client, pytest.raises(CallerError) as exc_info:
        client.Dummy.trigger_http_request()

    error = exc_info.value
    assert error.__cause__ is not None
    assert isinstance(error.__cause__, requests.exceptions.InvalidSchema)


def test_it_bubbles_plain_os_errors():
    # host is not relevant, the .verify path is accessed before a connection attempt is
    # even made
    client = APIClient(base_url="https://not-relevant")
    client.verify = "/tmp/path-does-not-exist/259ef66f-749a-4084-8ddf-5f4bb5ba5a01"
    with client, pytest.raises(OSError):
        client.Dummy.trigger_http_request()


# This test deliberately does not use VCR
@pytest.mark.parametrize("max_retries", [0, 1])
def test_read_timeouts_get_raised_with_timeout_error(max_retries: int):
    # the kernel accepts the connection, but nobody ever replies
    with (
        socket.create_server(("127.0.0.1", 0)) as server,
        APIClient(
            base_url=f"http://127.0.0.1:{server.getsockname()[1]}",
            request_kwargs={"timeout": 0.05},
        ) as client,
    ):
        retry = Retry(total=max_retries, backoff_factor=0)
        client.mount("http://", HTTPAdapter(max_retries=retry))
        with pytest.raises(ClientTimeoutError):
            client.Dummy.trigger_http_request()
