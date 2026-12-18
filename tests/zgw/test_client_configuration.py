import jwt
import pytest

from maykin_api_clients.contrib.zgw import CatalogiClient, ZakenClient
from maykin_api_clients.contrib.zgw.client import ZGWClient
from maykin_api_clients.core import TokenAuth, ZGWAuth

BASE_URL = "http://example.com/zaken/api/v1/"
# long enough for HS256, see RFC 7518 section 3.2
SECRET = "a-secret-of-at-least-32-bytes-long"
CLIENTS = [CatalogiClient, ZakenClient]


@pytest.mark.parametrize("client_class", CLIENTS)
def test_default_user_agent(client_class: type[ZGWClient]):
    client = client_class(BASE_URL)

    assert (
        client.headers["User-Agent"]
        == f"{client_class.__name__}/{client_class.version}"
    )


@pytest.mark.parametrize("client_class", CLIENTS)
def test_sets_user_agent_with_explicit_init_headers(client_class: type[ZGWClient]):
    client = client_class(BASE_URL, request_kwargs={"headers": {}})

    assert (
        client.headers["User-Agent"]
        == f"{client_class.__name__}/{client_class.version}"
    )


def test_keeps_explicit_user_agent():
    client = CatalogiClient(
        BASE_URL, request_kwargs={"headers": {"User-Agent": "m-zac/1.0"}}
    )

    assert client.headers["User-Agent"] == "m-zac/1.0"


def test_client_id_and_secret_set_zgw_auth():
    client = CatalogiClient(BASE_URL, client_id="client-id", secret="secret")

    assert isinstance(client.auth, ZGWAuth)
    assert client.auth.client_id == "client-id"


def test_user_goes_into_the_jwt():
    client = CatalogiClient(
        BASE_URL,
        client_id="client-id",
        secret=SECRET,
        user_id="employee-1",
        user_representation="Jane Doe",
    )

    assert isinstance(client.auth, ZGWAuth)
    claims = jwt.decode(client.auth.generate_jwt(), SECRET, algorithms=["HS256"])
    assert claims["user_id"] == "employee-1"
    assert claims["user_representation"] == "Jane Doe"


def test_jwt_is_not_attributed_to_the_tests_by_default():
    client = CatalogiClient(BASE_URL, client_id="client-id", secret=SECRET)

    assert isinstance(client.auth, ZGWAuth)
    claims = jwt.decode(client.auth.generate_jwt(), SECRET, algorithms=["HS256"])
    assert claims["user_id"] == ""
    assert claims["user_representation"] == ""


def test_explicit_auth_wins():
    client = CatalogiClient(
        BASE_URL,
        request_kwargs={"auth": TokenAuth("token")},
        client_id="client-id",
        secret="secret",
    )

    assert isinstance(client.auth, TokenAuth)


def test_no_auth_without_credentials():
    assert CatalogiClient(BASE_URL).auth is None
