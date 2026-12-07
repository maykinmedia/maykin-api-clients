from collections.abc import Iterator

import pytest
from bs4 import BeautifulSoup

from mac_test_services import ServiceHandle
from maykin_api_clients.contrib.open_product import OpenProductClient

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin"
# typically clients are pre-configured to accept JSON
ADMIN_ACCEPT_HEADER = {"Accept": "*/*"}


@pytest.fixture
def op_client(open_product: ServiceHandle) -> Iterator[OpenProductClient]:
    with open_product.api_client(OpenProductClient) as client:
        yield client


def get_csrf_token(html: str) -> str:
    """
    Extract the CSRF token from the hidden input of a Django form.
    """
    soup = BeautifulSoup(html, "html.parser")
    csrf_input = soup.select_one("form input[name='csrfmiddlewaretoken']")
    assert csrf_input is not None, "No CSRF token input found in the form"
    token = csrf_input.get("value")
    assert isinstance(token, str) and token, "CSRF token input has no value"
    return token


@pytest.fixture
def op_admin_session(op_client: OpenProductClient) -> Iterator[OpenProductClient]:
    """
    Obtain a logged in admin session to the test server.

    Not all resources can be created via the API - some must be created in the admin.
    Note that the client session is shared with the API client, so there's no actual
    cookie/session isolation. That's okay - whether we use token or session auth doesn't
    matter, as long as the test data gets created.
    """
    # load the login form to obtain the CSRF cookie + token
    admin_login = op_client.get("admin/login/", headers=ADMIN_ACCEPT_HEADER)
    admin_login.raise_for_status()
    csrf_token = get_csrf_token(admin_login.text)

    # submit the credentials
    login_response = op_client.post(
        "admin/login/",
        data={
            "csrfmiddlewaretoken": csrf_token,
            "admin_login_view-current_step": "auth",
            "auth-username": ADMIN_USERNAME,
            "auth-password": ADMIN_PASSWORD,
        },
        headers={**ADMIN_ACCEPT_HEADER, "Referer": admin_login.url},
        allow_redirects=False,
    )
    login_response.raise_for_status()
    assert login_response.status_code in (301, 302)
    assert "openproduct_sessionid" in op_client.cookies, (
        "No session cookie after admin login"
    )
    yield op_client
