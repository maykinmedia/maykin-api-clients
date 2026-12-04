from uuid import UUID

from maykin_api_clients.contrib.open_product import OpenProductClient, ProductTypeCreate

from .conftest import ADMIN_ACCEPT_HEADER, get_csrf_token

__all__ = ["_create_content_label_in_admin", "_create_producttype"]


def _create_content_label_in_admin(session: OpenProductClient, name: str) -> None:
    rel_path = "admin/producttypen/contentlabel/add/"
    add_page = session.get(rel_path, headers=ADMIN_ACCEPT_HEADER)
    add_page.raise_for_status()
    csrf_token = get_csrf_token(add_page.text)
    add_response = session.post(
        rel_path,
        data={
            "csrfmiddlewaretoken": csrf_token,
            "naam": name[:255],
        },
        headers=ADMIN_ACCEPT_HEADER,
        allow_redirects=False,
    )
    add_response.raise_for_status()
    assert add_response.status_code in (301, 302)


def _create_producttype(
    client: OpenProductClient,
    *,
    code: str = "TEST-PRODUCT-TYPE",
) -> UUID:
    # from service seed data
    baseline_theme = client.Thema.list().results[0]
    assert baseline_theme.naam == "Baseline thema"
    created_product_type = client.ProductType.create(
        payload=ProductTypeCreate(
            code=code,
            doelgroep="interne_organisatie",
            thema_uuids=[baseline_theme.uuid],
            naam="Test producttype",
            samenvatting="Short summary with <script>alert('XSS');</script>",
        )
    )
    return created_product_type.uuid
