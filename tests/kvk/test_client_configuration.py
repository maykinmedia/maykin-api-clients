from maykin_api_clients.contrib.kvk import (
    AuthenticationFailed,
    KvKClient,
    KvKResponseError,
    NotFound,
    __version__,
)
from maykin_api_clients.core.error_handling import resolve_error_class_for_status

BASE_URL = "https://example.com/api/"


def test_default_user_agent():
    client = KvKClient(BASE_URL, api_key="secret")

    assert client.headers["User-Agent"] == f"KvKClient/{__version__}"


def test_sets_user_agent_with_explicit_init_headers():
    client = KvKClient(BASE_URL, request_kwargs={"headers": {}}, api_key="secret")

    assert client.headers["User-Agent"] == f"KvKClient/{__version__}"


def test_keeps_explicit_user_agent():
    client = KvKClient(
        BASE_URL,
        request_kwargs={"headers": {"User-Agent": "m-zac/1.0"}},
        api_key="secret",
    )

    assert client.headers["User-Agent"] == "m-zac/1.0"


def test_sends_api_key_header():
    client = KvKClient(BASE_URL, api_key="secret")

    assert client.headers["apikey"] == "secret"


def test_error_classes():
    configs = [KvKClient.ERROR_CLASSES]

    assert resolve_error_class_for_status(401, configs) is AuthenticationFailed
    assert resolve_error_class_for_status(404, configs) is NotFound
    # without a dedicated class, the KvK base class still decodes the error body
    assert resolve_error_class_for_status(409, configs) is KvKResponseError
    assert resolve_error_class_for_status(500, configs) is KvKResponseError
