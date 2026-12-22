from typing import assert_type

import pytest

from maykin_api_clients.contrib.zgw import ZakenClient
from maykin_api_clients.contrib.zgw.zaken import (
    MedewerkerIdentificatie,
    MedewerkerRol,
    MedewerkerRolCreate,
    Rol,
    RolParams,
    ZaakParams,
)

from ..helpers import PublishedZaakType
from .helpers import _create_zaak


@pytest.mark.vcr
def test_medewerker_rollen(
    zaken_client: ZakenClient, published_zaaktype: PublishedZaakType
):
    zaak = _create_zaak(zaken_client, published_zaaktype, omschrijving="Roles")

    rol = zaken_client.Rol.create(
        payload=MedewerkerRolCreate(
            zaak=zaak.url,
            roltype=published_zaaktype.roltype.url,
            roltoelichting="Assigned case handler",
            betrokkene_identificatie=MedewerkerIdentificatie(
                identificatie="employee-1",
                achternaam="Jansen",
                voorletters="J.",
            ),
        )
    )

    assert_type(rol, Rol)
    assert isinstance(rol, MedewerkerRol)
    assert rol.betrokkene_type == "medewerker"
    assert rol.omschrijving_generiek == "behandelaar"
    assert rol.betrokkene_identificatie is not None
    assert rol.betrokkene_identificatie.achternaam == "Jansen"

    retrieved = zaken_client.Rol.retrieve(uuid=rol.uuid)
    assert_type(retrieved, Rol)
    assert retrieved == rol

    page = zaken_client.Rol.list(params=RolParams(zaak=zaak.url))
    assert page.results == [rol]

    page = zaken_client.Rol.list(
        params=RolParams(
            betrokkene_identificatie__medewerker__identificatie="employee-1"
        )
    )
    assert [r.url for r in page.results] == [rol.url]

    page = zaken_client.Rol.list(
        params=RolParams(
            betrokkene_identificatie__medewerker__identificatie="someone-else"
        )
    )
    assert page.count == 0

    page = zaken_client.Zaak.list(
        params=ZaakParams(
            rol__betrokkene_identificatie__medewerker__identificatie="employee-1"
        )
    )
    assert [c.url for c in page.results] == [zaak.url]
