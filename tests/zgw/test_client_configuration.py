from maykin_api_clients.contrib.zgw.client import ZGWClient
from maykin_api_clients.core import TokenAuth, ZGWAuth

BASE_URL = "http://example.com/zaken/api/v1/"


def test_default_user_agent():
    client = ZGWClient(BASE_URL)

    assert client.headers["User-Agent"].startswith("ZGWClient/")


def test_sets_user_agent_with_explicit_init_headers():
    client = ZGWClient(BASE_URL, request_kwargs={"headers": {}})

    assert client.headers["User-Agent"].startswith("ZGWClient/")


def test_keeps_explicit_user_agent():
    client = ZGWClient(
        BASE_URL, request_kwargs={"headers": {"User-Agent": "m-zac/1.0"}}
    )

    assert client.headers["User-Agent"] == "m-zac/1.0"


def test_user_agent_names_the_subclass():
    class ZakenClient(ZGWClient):
        pass

    assert ZakenClient(BASE_URL).headers["User-Agent"].startswith("ZakenClient/")


def test_client_id_and_secret_set_zgw_auth():
    client = ZGWClient(BASE_URL, client_id="client-id", secret="secret")

    assert isinstance(client.auth, ZGWAuth)
    assert client.auth.client_id == "client-id"


def test_explicit_auth_wins():
    client = ZGWClient(
        BASE_URL,
        request_kwargs={"auth": TokenAuth("token")},
        client_id="client-id",
        secret="secret",
    )

    assert isinstance(client.auth, TokenAuth)


def test_no_auth_without_credentials():
    assert ZGWClient(BASE_URL).auth is None
