from datetime import date
from uuid import UUID

import msgspec
import pytest
from ape_pie import APIClient, InvalidURLError

from maykin_api_clients.contrib.zgw.common import (
    PaginationParams,
    ZGWSchemaStruct,
    uuid_from_url,
)
from maykin_api_clients.core import UNSET, UnsetType, as_json, as_params


class LookupParams(PaginationParams):
    rol__betrokkene_identificatie__medewerker__identificatie: str | UnsetType = UNSET
    einddatum__isnull: bool | UnsetType = UNSET


class Resource(ZGWSchemaStruct):
    url: str
    einddatum_gepland: date | None = None


def test_query_params_keep_double_underscore_lookups():
    params = LookupParams(
        page_size=10,
        rol__betrokkene_identificatie__medewerker__identificatie="employee-1",
        einddatum__isnull=True,
    )

    assert as_params(params) == [
        ("pageSize", "10"),
        ("rol__betrokkeneIdentificatie__medewerker__identificatie", "employee-1"),
        ("einddatum__isnull", "true"),
    ]


def test_unset_query_params_are_left_out():
    assert as_params(PaginationParams()) == []


def test_attributes_are_camel_case_in_json():
    resource = msgspec.convert(
        {"url": "http://example.com/1", "einddatumGepland": "2026-02-10"},
        type=Resource,
    )

    assert resource.einddatum_gepland == date(2026, 2, 10)
    assert as_json(resource) == {
        "url": "http://example.com/1",
        "einddatumGepland": "2026-02-10",
    }


def test_structs_are_keyword_only():
    with pytest.raises(TypeError):
        Resource("http://example.com/1")  # pyright: ignore[reportCallIssue]


BASE_URL = "http://example.com/catalogi/api/v1/"
UUID_1 = UUID("d6a1c2e0-3b4f-4c5d-9e8f-0a1b2c3d4e5f")


def test_uuid_from_url():
    client = APIClient(BASE_URL)

    uuid = uuid_from_url(client, f"{BASE_URL}zaaktypen/{UUID_1}", "zaaktypen/{uuid}")

    assert uuid == UUID_1


def test_uuid_from_url_outside_base_url():
    client = APIClient(BASE_URL)

    with pytest.raises(InvalidURLError):
        uuid_from_url(
            client,
            f"http://other.example.com/catalogi/api/v1/zaaktypen/{UUID_1}",
            "zaaktypen/{uuid}",
        )


def test_uuid_from_url_of_another_resource():
    client = APIClient(BASE_URL)

    with pytest.raises(ValueError):
        uuid_from_url(client, f"{BASE_URL}statustypen/{UUID_1}", "zaaktypen/{uuid}")
