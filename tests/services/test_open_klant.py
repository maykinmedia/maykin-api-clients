"""
Smoke tests for the Open Klant test stack, see docker/ and service-manager/.
"""

import pytest

from mac_test_services import ServiceHandle

pytestmark = [pytest.mark.vcr]

PARTIJ = {
    "soortPartij": "persoon",
    "indicatieActief": True,
    "indicatieGeheimhouding": False,
    "voorkeurstaal": "nld",
    "partijIdentificatie": {
        "contactnaam": {
            "voorletters": "J",
            "voornaam": "Jan",
            "voorvoegselAchternaam": "",
            "achternaam": "Jansen",
        }
    },
    "digitaleAdressen": [],
    "rekeningnummers": [],
    "voorkeursDigitaalAdres": None,
    "voorkeursRekeningnummer": None,
}


def test_authenticated_and_reset(open_klant: ServiceHandle):
    with open_klant.api_client(path="klantinteracties/api/v1/") as client:
        assert client.get("partijen").json()["count"] == 0

        client.post("partijen", json=PARTIJ).raise_for_status()
        assert client.get("partijen").json()["count"] == 1

        open_klant.reset()

        assert client.get("partijen").json()["count"] == 0
