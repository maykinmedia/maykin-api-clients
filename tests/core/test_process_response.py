"""
Laws of response processing, without the dummy API: every status code and body.
"""

import json

import pytest
import requests
from hypothesis import example, given, strategies as st

from maykin_api_clients.core import (
    BaseSchemaStruct,
    ClientDecodeError,
    ClientError,
    ClientHTTPResponseError,
)
from maykin_api_clients.core.error_handling import ErrorClassesConfiguration
from maykin_api_clients.core.operations import process_response


class Body(BaseSchemaStruct):
    detail: str


class GenericError(ClientHTTPResponseError[Body]):
    pass


class SpecificError(GenericError):
    pass


# the oracle for the decoded shape, independent of __error_shape__
SHAPES: dict[type[ClientHTTPResponseError[Body]], type[Body] | None] = {
    ClientHTTPResponseError: None,
    GenericError: Body,
    SpecificError: Body,
}


def make_response(status: int, body: bytes) -> requests.Response:
    response = requests.Response()
    response.status_code = status
    response._content = body
    response.url = "https://api.example.com/things/1"
    return response


def expected_class(
    status: int, config: ErrorClassesConfiguration
) -> type[ClientHTTPResponseError]:
    category = f"{status // 100}xx"
    assert category in ("4xx", "5xx")
    for key in (status, category):
        if key in config:
            return config[key]
    return ClientHTTPResponseError


# (body, the Body it decodes into or None)
valid_bodies = st.text().map(
    lambda s: (json.dumps({"detail": s}).encode(), Body(detail=s))
)
invalid_bodies = st.one_of(
    st.just(b""),
    st.text().map(lambda s: f"<html><body>{s}</body></html>".encode()),  # proxy page
    st.text().map(lambda s: json.dumps({"detail": s}).encode()[:-1]),  # truncated
    st.integers().map(lambda i: json.dumps({"detail": i}).encode()),  # wrong shape
).map(lambda body: (body, None))
bodies = st.one_of(valid_bodies, invalid_bodies)
error_classes = st.sampled_from(list(SHAPES))


@st.composite
def error_statuses_and_configs(draw: st.DrawFn):
    """
    An error status and a configuration, with or without an entry for it.

    The lookup can only observe the status itself, "4xx" and "5xx": draw each of those
    in or out, plus entries for other statuses.
    """
    status = draw(st.integers(400, 599))
    config = draw(
        st.dictionaries(
            st.integers(400, 599).filter(lambda s: s != status), error_classes
        )
    )
    for key in draw(st.sets(st.sampled_from([status, "4xx", "5xx"]))):
        # pyright doesn't understand the literal 4xx or 5xx
        config[key] = draw(error_classes)  # pyright: ignore[reportArgumentType]
    return status, config


@given(status_and_config=error_statuses_and_configs(), body=bodies)
# the edges of the umbrella ranges
@example(status_and_config=(400, {"4xx": GenericError}), body=(b"", None))
@example(status_and_config=(499, {"4xx": GenericError}), body=(b"", None))
@example(status_and_config=(500, {"5xx": GenericError}), body=(b"", None))
@example(status_and_config=(599, {"5xx": GenericError}), body=(b"", None))
def test_error_response_raises_most_specific_class(
    status_and_config: tuple[int, ErrorClassesConfiguration],
    body: tuple[bytes, Body | None],
):
    status, config = status_and_config
    content, decoded = body
    response = make_response(status, content)

    with pytest.raises(ClientHTTPResponseError) as exc_info:
        process_response(response, into=Body, error_classes=(config,))

    exc = exc_info.value
    assert type(exc) is expected_class(status, config)
    assert exc.status_code == status
    assert exc.response is response
    assert isinstance(exc.__cause__, requests.HTTPError)
    if SHAPES[type(exc)] is None:
        assert (exc.response_data, exc.decode_error) == (None, None)
    elif decoded is not None:
        assert (exc.response_data, exc.decode_error) == (decoded, None)
    else:
        assert exc.response_data is None
        assert isinstance(exc.decode_error, ClientDecodeError)


@given(
    status=st.integers(100, 599),
    content=st.one_of(st.binary(), bodies.map(lambda b: b[0])),
)
@example(status=204, content=b"")
@example(status=304, content=b"")
def test_only_own_exceptions_leave_the_library(status: int, content: bytes):
    try:
        result = process_response(
            make_response(status, content), into=Body, error_classes=({},)
        )
    except ClientError:
        return
    assert isinstance(result, Body)


@given(
    status=st.integers(200, 299).filter(lambda s: s not in (204, 205)),
    body=valid_bodies,
)
def test_success_response_with_documented_body_decodes(
    status: int, body: tuple[bytes, Body | None]
):
    content, decoded = body
    response = make_response(status, content)

    assert process_response(response, into=Body, error_classes=({},)) == decoded


def test_unresolvable_error_shape_fails_at_class_creation():
    with pytest.raises(TypeError):

        class NotFound(ClientHTTPResponseError["Body"]):
            pass


def test_misconfigured_error_class_fails_at_class_creation():
    with pytest.raises(TypeError):

        class NotFound(ClientHTTPResponseError[Body, Body]):  # pyright: ignore[reportInvalidTypeArguments]
            pass
