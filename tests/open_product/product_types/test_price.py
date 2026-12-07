from datetime import date
from uuid import UUID

import pytest

from maykin_api_clients.contrib.open_product import OpenProductClient, PrijsParams

from ..helpers import _create_producttype


def _create_price(client: OpenProductClient, producttype_uuid: UUID) -> UUID:
    # TODO: replace with write operations once they're implemented
    create_response = client.post(
        "producttypen/api/v1/prijzen",
        json={
            "producttype_uuid": str(producttype_uuid),
            "actief_vanaf": date.today().isoformat(),
            "prijsopties": [
                {
                    "bedrag": "5.00",
                    "beschrijving": "Description with <script>alert('XSS');</script>",
                }
            ],
        },
    )
    create_response.raise_for_status()
    assert create_response.status_code == 201
    return UUID(create_response.json()["uuid"])


@pytest.mark.vcr
def test_list_prices(op_client: OpenProductClient):
    producttype_uuid = _create_producttype(op_client)
    price_uuid = _create_price(op_client, producttype_uuid)

    response = op_client.Prijs.list()

    prices = response.results
    assert len(prices) == 1
    assert prices[0].uuid == price_uuid


@pytest.mark.vcr
def test_list_prices_with_params(op_client: OpenProductClient):
    producttype1_uuid = _create_producttype(op_client)
    price1_uuid = _create_price(op_client, producttype1_uuid)
    producttype2_uuid = _create_producttype(op_client, code="TEST-PRODUCT-TYPE2")

    prices1 = op_client.Prijs.list(
        params=PrijsParams(producttype__uuid=producttype1_uuid)
    ).results
    assert len(prices1) == 1
    assert prices1[0].uuid == price1_uuid

    prices2 = op_client.Prijs.list(
        params=PrijsParams(producttype__uuid=producttype2_uuid)
    ).results
    assert len(prices2) == 0
