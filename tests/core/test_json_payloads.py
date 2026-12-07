from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from requests import Response

from maykin_api_clients.core import BaseClient


@pytest.fixture(scope="session")
def client():
    with BaseClient(base_url="http://localhost:8000") as client:
        yield client


@pytest.mark.vcr
def test_json_payload_supports_serialization_of_complex_types(client: BaseClient):
    payload = {
        "uuid": uuid4(),
        "datetime": datetime(2026, 1, 1, tzinfo=UTC),
        "decimal": Decimal(420),
    }

    response = client.post("irrelevant", json=payload)

    # asserts that we did an HTTP roundtrip instead of crashing during json
    # serialization
    assert isinstance(response, Response)
