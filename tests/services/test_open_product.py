"""
Smoke tests for the Open Product test stack, see docker/ and service-manager/.
"""

import pytest
from vcr.cassette import Cassette

from mac_test_services import ServiceHandle
from maykin_api_clients.contrib.open_product import OpenProductClient
from maykin_api_clients.contrib.open_product.product_types.product_types import (
    ProductTypeCreate,
)

pytestmark = [pytest.mark.vcr]


def test_baseline_is_seeded_and_reset(
    vcr: Cassette | None,
    open_product: ServiceHandle,
):
    with open_product.api_client(client_class=OpenProductClient) as client:
        themes = client.Thema.list()
        # created by the seeder, see mac_test_services/definitions.py
        assert len(themes.results) == 1
        theme = themes.results[0]
        assert theme.naam == "Baseline thema"

        # check there are no product types initially, create one and reset afterwards
        product_types = client.ProductType.list()
        assert product_types.count == 0

        client.ProductType.create(
            payload=ProductTypeCreate(
                naam="Producttype",
                code="TEST",
                doelgroep="interne_organisatie",
                samenvatting="Samenvatting",
                thema_uuids=[theme.uuid],
            )
        )

        product_types = client.ProductType.list()
        assert product_types.count == 1

        open_product.reset()

        product_types = client.ProductType.list()
        assert product_types.count == 0

    # ensure that the seeder calls are not in the cassettes (and that test service
    # injection is done before vcr is set up)
    if vcr is not None:
        theme_requests = [
            req for req in vcr.requests if req.path == "/producttypen/api/v1/themas"
        ]
        assert len(theme_requests) >= 1
        # we do *not* expect the POST call from the seeding in the cassette
        assert all(req.method == "GET" for req in theme_requests)
