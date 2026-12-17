from uuid import UUID

import pytest

from maykin_api_clients.contrib.open_product import (
    ContentParams,
    OpenProductClient,
    ProductTypeCreate,
    ProductTypeParams,
    ProductTypeUpdate,
)
from maykin_api_clients.core.exceptions import ClientHTTPResponseError

from ..helpers import _create_content_label_in_admin, _create_producttype


@pytest.fixture
def producttype_uuids(op_client: OpenProductClient) -> list[UUID]:
    return [
        _create_producttype(op_client, code="PARKVER"),
        _create_producttype(op_client, code="ACODE"),
    ]


@pytest.mark.vcr
def test_list_product_types(
    op_client: OpenProductClient, producttype_uuids: list[UUID]
):
    response = op_client.ProductType.list()
    product_types = response.results

    assert len(product_types) == 2
    assert {pt.uuid for pt in product_types} == set(producttype_uuids)


@pytest.mark.vcr
def test_list_product_types_with_params(
    op_client: OpenProductClient, producttype_uuids: list[UUID]
):
    response = op_client.ProductType.list(params=ProductTypeParams(code="PARKVER"))
    product_types = response.results

    assert len(product_types) == 1
    assert product_types[0].uuid in producttype_uuids


@pytest.mark.vcr
def test_retrieve_product_type(
    op_client: OpenProductClient,
    producttype_uuids: list[UUID],
):
    product_type = op_client.ProductType.retrieve(uuid=producttype_uuids[0])

    assert product_type.code == "PARKVER"


@pytest.mark.vcr
def test_missing_product_type(op_client: OpenProductClient):
    with pytest.raises(ClientHTTPResponseError) as exc_info:
        op_client.ProductType.retrieve(
            uuid=UUID("cbbae448-42fb-4046-bd38-465563b6527d")
        )

    error = exc_info.value
    assert error.status_code == 404


@pytest.mark.vcr
def test_create_product_type(op_client: OpenProductClient):
    baseline_theme = op_client.Thema.list().results[0]
    payload = ProductTypeCreate(
        doelgroep="interne_organisatie",
        thema_uuids=[baseline_theme.uuid],
        naam="ACME product",
        code="ACODE",
        samenvatting="test",
    )

    product_type = op_client.ProductType.create(payload=payload)

    assert product_type.uuid is not None
    assert product_type.doelgroep == "interne_organisatie"
    assert product_type.naam == "ACME product"
    assert product_type.code == "ACODE"
    assert product_type.samenvatting == "test"
    assert product_type.themas[0].uuid == baseline_theme.uuid


@pytest.mark.vcr
def test_update_product_type(
    op_client: OpenProductClient,
    producttype_uuids: list[UUID],
):
    product_type = op_client.ProductType.retrieve(uuid=producttype_uuids[0])
    update_payload = ProductTypeUpdate(
        doelgroep="samenwerkingspartners",
        thema_uuids=[product_type.themas[0].uuid],
        naam="Renamed",
        code="OTHERCODE",
        samenvatting="updated!",
        keywords=["akeyword"],
    )

    updated_product_type = op_client.ProductType.update(
        uuid=producttype_uuids[0],
        payload=update_payload,
    )

    assert updated_product_type.doelgroep == "samenwerkingspartners"
    assert updated_product_type.naam == "Renamed"
    assert updated_product_type.code == "OTHERCODE"
    assert updated_product_type.samenvatting == "updated!"
    assert updated_product_type.keywords == ["akeyword"]


@pytest.mark.vcr
def test_delete_product_type(op_client: OpenProductClient):
    uuid = _create_producttype(op_client, code="PARKVER")

    op_client.ProductType.destroy(uuid=uuid)

    assert op_client.ProductType.list().count == 0


@pytest.mark.vcr
def test_list_content(
    op_client: OpenProductClient, op_admin_session: OpenProductClient
):
    # create some content first
    _create_content_label_in_admin(op_admin_session, name="Voorwaarden")
    _create_content_label_in_admin(op_admin_session, name="Eisen")
    uuid = _create_producttype(op_client, code="PARKVER")
    op_client.post(
        "producttypen/api/v1/content",
        json={
            "content": (
                "Lorem ipsum dolor sit amet, consectetur adipiscing elit. Vestibulum "
                "porttitor pulvinar magna, at maximus diam maximus ut."
            ),
            "producttype_uuid": str(uuid),
            "labels": ["Eisen"],
        },
    ).raise_for_status()
    op_client.post(
        "producttypen/api/v1/content",
        json={
            "content": (
                "Praesent gravida est ipsum, a commodo risus vulputate eu. Quisque "
                "sollicitudin ex in leo fermentum aliquet."
            ),
            "producttype_uuid": str(uuid),
            "labels": ["Voorwaarden"],
        },
    ).raise_for_status()

    # without params
    content = op_client.ProductType.list_content(uuid=uuid)

    assert len(content) == 2
    assert content[0].labels == ["Eisen"]
    assert content[1].labels == ["Voorwaarden"]

    # with filtering on labels
    params = ContentParams(labels=["Voorwaarden"])
    filtered_content = op_client.ProductType.list_content(uuid=uuid, params=params)

    assert len(filtered_content) == 1
    assert filtered_content[0].labels == ["Voorwaarden"]
