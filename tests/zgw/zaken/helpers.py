from datetime import date

from maykin_api_clients.contrib.zgw import ZakenClient
from maykin_api_clients.contrib.zgw.zaken import Zaak, ZaakCreate

from ..helpers import RSIN, PublishedZaakType

__all__ = ["_create_zaak"]


def _create_zaak(
    client: ZakenClient, setup: PublishedZaakType, *, omschrijving: str
) -> Zaak:
    return client.Zaak.create(
        payload=ZaakCreate(
            zaaktype=setup.zaaktype.url,
            bronorganisatie=RSIN,
            verantwoordelijke_organisatie=RSIN,
            startdatum=date(2026, 2, 1),
            omschrijving=omschrijving,
        )
    )
