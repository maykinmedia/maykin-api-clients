"""
Smoke tests for the Open Forms test stack, see docker/ and service-manager/.
"""

import pytest

from mac_test_services import ServiceHandle

pytestmark = [pytest.mark.vcr]


def test_authenticated_and_reset(open_forms: ServiceHandle):
    with open_forms.api_client(path="api/v2/") as client:
        assert client.get("form-definitions").json()["count"] == 0

        client.post(
            "form-definitions",
            json={"name": "Smoke test", "configuration": {"components": []}},
        ).raise_for_status()
        assert client.get("form-definitions").json()["count"] == 1

        open_forms.reset()

        assert client.get("form-definitions").json()["count"] == 0
