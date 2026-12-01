from collections.abc import Sequence

from maykin_api_clients.contrib.brp import (
    BadRequestFoutbericht,
    BRPClient,
    Persoon,
    PersoonBeperkt,
    RaadpleegMetBurgerservicenummer,
)
from maykin_api_clients.core import UNSET, ClientResponseError, UnsetType


def raadpleeg(client: BRPClient, bsn: str, fields: list[str]) -> Persoon:
    """
    Look up a single persoon by BSN.
    """
    response = client.Personen.raadpleeg_met_burgerservicenummer(
        query=RaadpleegMetBurgerservicenummer(burgerservicenummer=[bsn], fields=fields)
    )
    assert response.personen is not UNSET
    assert len(response.personen) == 1
    return response.personen[0]


def bsns(personen: Sequence[PersoonBeperkt] | UnsetType) -> set[str | UnsetType]:
    """
    The BSNs of the persons in a search result (which may be absent if empty).
    """
    return {persoon.burgerservicenummer for persoon in personen or []}


def assert_params_validation_error(
    exc: ClientResponseError, *, name: str, code: str
) -> None:
    """
    Assert the error is the API's validation error for (only) the given parameter.
    """
    assert exc.status_code == 400
    assert isinstance(exc.body, BadRequestFoutbericht)
    assert exc.body.code == "paramsValidation"
    assert exc.body.invalid_params is not UNSET
    assert [(param.name, param.code) for param in exc.body.invalid_params] == [
        (name, code)
    ]
