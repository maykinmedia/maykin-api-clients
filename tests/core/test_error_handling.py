"""
Test the pluggable error handling for a client against the dummy API service.
"""

from __future__ import annotations

from types import NoneType
from typing import ClassVar, Literal, assert_type
from uuid import UUID

import pytest
import requests

from maykin_api_clients.core import (
    UNSET,
    BaseClient,
    BaseQueryParams,
    BaseResource,
    BaseSchemaStruct,
    ClientHTTPResponseError,
    ProgrammerError,
    UnsetType,
    as_params,
    operation,
)
from maykin_api_clients.core.exceptions import ClientIOError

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


class GenericError(ClientHTTPResponseError[ErrorShape]):
    pass


class PermissionDenied(GenericError):
    pass


class CustomErrorShape(BaseSchemaStruct, rename="camel"):
    description: str
    custom_attribute: str = "custom"


class CustomPermissionDenied(ClientHTTPResponseError[CustomErrorShape]):
    pass


class CustomGenericError(ClientHTTPResponseError[CustomErrorShape]):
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
            "5xx": CustomGenericError,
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


class DummyResource(BaseResource["APIClient"]):
    @operation("irrelevant")
    def make_http_request(self, _url_path: str, **kwargs):
        return (self.http_client.get(_url_path), NoneType)


class APIClient(BaseClient):
    ERROR_CLASSES: ClassVar = {
        "4xx": GenericError,
        403: PermissionDenied,
        "5xx": GenericError,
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
    with pytest.raises(GenericError) as exc_info:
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
    with pytest.raises(GenericError) as exc_info:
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
    with pytest.raises(GenericError) as exc_info:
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
    assert GenericError.__error_shape__ is ErrorShape
    assert NotFound.__error_shape__ is ErrorShape
    assert SpecificNotFound.__error_shape__ is ErrorShape


@pytest.mark.parametrize(
    "status_code,expected_error_cls,test_custom_attribute",
    [
        # fall back to client default
        (400, GenericError, False),
        (401, GenericError, False),
        (404, GenericError, False),
        # use operation-specific override
        (403, CustomPermissionDenied, True),
        (500, CustomGenericError, True),
        (501, CustomGenericError, True),
        (502, CustomGenericError, True),
        (503, CustomGenericError, True),
        (504, CustomGenericError, True),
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
        assert isinstance(error, CustomPermissionDenied | CustomGenericError)
        assert error.response_data is not None
        assert error.response_data.custom_attribute == "custom"


#
# Tests - errors encountered while trying to make a request
#


# This test deliberately does not use VCR
def test_it_raises_own_library_error_for_dns_failures():
    client = APIClient(base_url="http://api.invalid:1337")
    with client, pytest.raises(ClientIOError) as exc_info:
        client.Dummy.make_http_request()

    error = exc_info.value
    assert error.__cause__ is not None
    assert isinstance(error.__cause__, requests.ConnectionError)


# This test deliberately does not use VCR
def test_programmer_mistakes_get_raised_with_programmer_error():
    # missing protocol, invalid port number -> requests chokes and throws an error
    client = APIClient(base_url="api.invalid:9999999999")
    with client, pytest.raises(ProgrammerError) as exc_info:
        client.Dummy.make_http_request()

    error = exc_info.value
    assert error.__cause__ is not None
    assert isinstance(error.__cause__, requests.exceptions.InvalidSchema)


def test_it_bubbles_plain_os_errors():
    # host is not relevant, the .verify path is accessed before a connection attempt is
    # even made
    client = APIClient(base_url="https://not-relevant")
    client.verify = "/tmp/path-does-not-exist/259ef66f-749a-4084-8ddf-5f4bb5ba5a01"
    with client, pytest.raises(OSError):
        client.Dummy.make_http_request()
