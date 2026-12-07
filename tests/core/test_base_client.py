from maykin_api_clients.core import BaseClient


class Client(BaseClient):
    DEFAULT_ACCEPT_HEADER = "application/custom+json"


def test_can_initialize_client_with_accept_header():
    client = Client(
        base_url="https://example.com",
        request_kwargs={
            "headers": {"Accept": "application/problem+json"},
        },
    )

    assert "accept" in client.headers
    assert "Accept" in client.headers
    assert (
        client.headers["accept"]
        == client.headers["ACCEPT"]
        == "application/problem+json"
    )


def test_overrides_default_accept_header():
    client = Client(base_url="https://example.com")

    assert client.headers["Accept"] == "application/custom+json"
