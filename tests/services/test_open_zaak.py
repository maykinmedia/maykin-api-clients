"""
Smoke tests for the Open Zaak test stack, see docker/ and service-manager/.
"""

import pytest

from mac_test_services import ServiceHandle

pytestmark = [pytest.mark.vcr]


def test_baseline_is_seeded_and_reset(open_zaak: ServiceHandle):
    with open_zaak.api_client(path="catalogi/api/v1/") as client:
        # created by the seeder, see mac_test_services/definitions.py
        assert client.get("catalogussen").json()["count"] == 1

        client.post(
            "catalogussen",
            json={
                "domein": "SMOKE",
                "rsin": "000000000",
                "contactpersoonBeheerNaam": "Test",
            },
        ).raise_for_status()
        assert client.get("catalogussen").json()["count"] == 2

        open_zaak.reset()

        assert client.get("catalogussen").json()["count"] == 1
