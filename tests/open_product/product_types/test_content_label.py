import pytest

from maykin_api_clients.contrib.open_product import OpenProductClient

from ..helpers import _create_content_label_in_admin


@pytest.mark.vcr
def test_list_content_labels(
    op_client: OpenProductClient,
    op_admin_session: OpenProductClient,
):
    # create some test data
    _create_content_label_in_admin(op_admin_session, name="Voorwaarden")
    _create_content_label_in_admin(op_admin_session, name="Eisen")

    response = op_client.ContentLabel.list()

    content_labels = response.results
    assert len(content_labels) == 2
    # open product orders content labels by descending database ID
    label_names = {content_label.naam for content_label in content_labels}
    assert label_names == {"Eisen", "Voorwaarden"}
