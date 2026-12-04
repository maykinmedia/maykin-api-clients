"""
Smoke tests for the Open Product test stack, see docker/ and service-manager/.
"""

import pytest

from mac_test_services import ServiceHandle

pytestmark = [pytest.mark.vcr]


def test_baseline_is_seeded_and_reset(open_product: ServiceHandle):
    with open_product.api_client(path="producttypen/api/v1/") as client:
        themes = client.get("themas").json()
        # created by the seeder, see mac_test_services/definitions.py
        assert [theme["naam"] for theme in themes["results"]] == ["Baseline thema"]

        client.post(
            "themas",
            json={"naam": "Test thema", "hoofd_thema": None, "producttype_uuids": []},
        ).raise_for_status()
        assert client.get("themas").json()["count"] == 2

        open_product.reset()

        assert client.get("themas").json()["count"] == 1
