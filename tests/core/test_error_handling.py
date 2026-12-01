from http import HTTPStatus
from typing import ClassVar

import pytest
import requests
from ape_pie import APIClient

from maykin_api_clients.core import (
    BaseResource,
    BaseSchemaStruct,
    ClientIOError,
    ClientResponseError,
    ErrorMap,
    operation,
)
from maykin_api_clients.core.errors import resolve_error_type
from maykin_api_clients.core.operations import process_response


class Thing(BaseSchemaStruct):
    name: str


class ErrorBody(BaseSchemaStruct):
    detail: str


class NotFoundBody(BaseSchemaStruct):
    message: str


def make_response(status_code: int, content: bytes = b"") -> requests.Response:
    response = requests.Response()
    response.status_code = status_code
    response.reason = HTTPStatus(status_code).phrase
    response.url = "https://example.com/api/things"
    response._content = content
    return response


class ThingResource(BaseResource["Client"]):
    """
    Resource whose operations return canned responses instead of making HTTP calls.
    """

    errors: ClassVar[ErrorMap] = {"default": ErrorBody}

    @operation("things")
    def retrieve(self, _url_path: str, *, response: requests.Response):
        return response, Thing

    @operation("things", errors={404: NotFoundBody})
    def retrieve_with_errors(self, _url_path: str, *, response: requests.Response):
        return response, Thing

    @operation("things")
    def list(self, _url_path: str, **kwargs):
        return self.http_client.get(_url_path), Thing


class Client(APIClient):
    Thing = ThingResource()


@pytest.mark.parametrize(
    ("status_code", "expected"),
    [
        (404, "exact"),
        (400, "range"),
        (500, "default"),
    ],
)
def test_resolve_error_type_most_specific_wins(status_code: int, expected: str):
    errors = {404: "exact", "4XX": "range", "default": "default"}

    assert resolve_error_type(errors, status_code) == expected


def test_resolve_error_type_without_match():
    assert resolve_error_type({404: ErrorBody}, 500) is None


def test_success_response_is_decoded():
    response = make_response(200, b'{"name": "foo"}')

    result = ThingResource().retrieve(response=response)

    assert result == Thing(name="foo")


def test_error_response_raises_with_decoded_body():
    response = make_response(400, b'{"detail": "nope"}')

    with pytest.raises(ClientResponseError) as exc_info:
        ThingResource().retrieve(response=response)

    exc = exc_info.value
    assert exc.status_code == 400
    assert exc.response is response
    assert exc.body == ErrorBody(detail="nope")
    assert str(exc) == "400 Bad Request for url: https://example.com/api/things"


def test_operation_errors_take_precedence_over_resource_errors():
    resource = ThingResource()

    with pytest.raises(ClientResponseError) as exc_info:
        resource.retrieve_with_errors(response=make_response(404, b'{"message": "x"}'))
    assert exc_info.value.body == NotFoundBody(message="x")

    # the resource errors still apply to the other status codes
    with pytest.raises(ClientResponseError) as exc_info:
        resource.retrieve_with_errors(response=make_response(400, b'{"detail": "y"}'))
    assert exc_info.value.body == ErrorBody(detail="y")


def test_returning_override_keeps_declared_errors():
    response = make_response(400, b'{"detail": "nope"}')

    with pytest.raises(ClientResponseError) as exc_info:
        ThingResource().retrieve.returning(dict)(response=response)

    assert exc_info.value.body == ErrorBody(detail="nope")


def test_error_type_can_be_a_union():
    response = make_response(422, b'["field is required"]')

    with pytest.raises(ClientResponseError) as exc_info:
        process_response(response, into=Thing, errors={422: ErrorBody | list[str]})

    assert exc_info.value.body == ["field is required"]


def test_error_body_not_matching_declared_type():
    # e.g. an empty 401 response, while the API declares a JSON error body
    response = make_response(401, b"")

    with pytest.raises(ClientResponseError) as exc_info:
        ThingResource().retrieve(response=response)

    assert exc_info.value.status_code == 401
    assert exc_info.value.body is None


def test_error_without_declared_type():
    response = make_response(500, b'{"detail": "boom"}')

    with pytest.raises(ClientResponseError) as exc_info:
        process_response(response, into=Thing)

    assert exc_info.value.body is None


def test_transport_errors_are_wrapped():
    # nothing listens on port 1
    with (
        Client(base_url="http://localhost:1/") as client,
        pytest.raises(ClientIOError) as exc_info,
    ):
        client.Thing.list()

    assert isinstance(exc_info.value.__cause__, requests.ConnectionError)
