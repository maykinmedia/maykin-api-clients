from uuid import UUID

import pytest

from maykin_api_clients.contrib.open_product import OpenProductClient, ThemaParams

from ..helpers import _create_producttype


@pytest.mark.vcr
def test_list_themes(op_client: OpenProductClient):
    response = op_client.Thema.list()

    # the test seeding sets up one theme
    themes = response.results
    assert len(themes) == 1
    assert themes[0].naam == "Baseline thema"


@pytest.mark.vcr
def test_list_themes_with_params(op_client: OpenProductClient):
    producttype_uuid = _create_producttype(op_client)

    themes1 = op_client.Thema.list(
        params=ThemaParams(producttypen__uuid=producttype_uuid)
    ).results

    assert len(themes1) == 1
    assert themes1[0].naam == "Baseline thema"

    # UUID that doesn't exist - expect no results
    themes2 = op_client.Thema.list(
        params=ThemaParams(
            producttypen__uuid=UUID("7befa55d-f747-433c-bc4c-754ed5a1f82d")
        )
    ).results
    assert len(themes2) == 0
