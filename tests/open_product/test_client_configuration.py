from maykin_api_clients.contrib.open_product.client import OpenProductClient


def test_default_user_agent(op_client: OpenProductClient):
    assert op_client.headers["User-Agent"].startswith("OpenProductClient")


def test_sets_user_agent_with_explict_init_headers():
    client = OpenProductClient(
        base_url="https://example.com",
        request_kwargs={"headers": {}},
    )

    assert client.headers["User-Agent"].startswith("OpenProductClient")


def test_uses_language_negotiation_by_default(op_client: OpenProductClient):
    assert "Accept-Language" in op_client.headers
