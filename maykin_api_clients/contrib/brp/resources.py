"""
The API has a single operation (``POST /personen``) whose request and response are
tagged unions: the query ``type`` determines the search and the shape of the result.
Each query type is exposed as its own operation instead, so every search has a precise
return type - named after the query type in the spec.
"""

from maykin_api_clients.core import as_json, operation

from .common import BRPResource
from .queries import (
    RaadpleegMetBurgerservicenummer,
    ZoekMetAdresseerbaarObjectIdentificatie,
    ZoekMetGeslachtsnaamEnGeboortedatum,
    ZoekMetNaamEnGemeenteVanInschrijving,
    ZoekMetNummeraanduidingIdentificatie,
    ZoekMetPostcodeEnHuisnummer,
    ZoekMetStraatHuisnummerEnGemeenteVanInschrijving,
)
from .structs import (
    RaadpleegMetBurgerservicenummerResponse,
    ZoekMetAdresseerbaarObjectIdentificatieResponse,
    ZoekMetGeslachtsnaamEnGeboortedatumResponse,
    ZoekMetNaamEnGemeenteVanInschrijvingResponse,
    ZoekMetNummeraanduidingIdentificatieResponse,
    ZoekMetPostcodeEnHuisnummerResponse,
    ZoekMetStraatHuisnummerEnGemeenteVanInschrijvingResponse,
)


class PersonenResource(BRPResource):
    @operation("personen")
    def raadpleeg_met_burgerservicenummer(
        self, _url_path: str, *, query: RaadpleegMetBurgerservicenummer
    ):
        """
        Look up (up to 20) persons by BSN - returns the full persoon data.
        """
        return (
            self.http_client.post(_url_path, json=as_json(query)),
            RaadpleegMetBurgerservicenummerResponse,
        )

    @operation("personen")
    def zoek_met_geslachtsnaam_en_geboortedatum(
        self, _url_path: str, *, query: ZoekMetGeslachtsnaamEnGeboortedatum
    ):
        return (
            self.http_client.post(_url_path, json=as_json(query)),
            ZoekMetGeslachtsnaamEnGeboortedatumResponse,
        )

    @operation("personen")
    def zoek_met_naam_en_gemeente_van_inschrijving(
        self, _url_path: str, *, query: ZoekMetNaamEnGemeenteVanInschrijving
    ):
        return (
            self.http_client.post(_url_path, json=as_json(query)),
            ZoekMetNaamEnGemeenteVanInschrijvingResponse,
        )

    @operation("personen")
    def zoek_met_postcode_en_huisnummer(
        self, _url_path: str, *, query: ZoekMetPostcodeEnHuisnummer
    ):
        return (
            self.http_client.post(_url_path, json=as_json(query)),
            ZoekMetPostcodeEnHuisnummerResponse,
        )

    @operation("personen")
    def zoek_met_straat_huisnummer_en_gemeente_van_inschrijving(
        self, _url_path: str, *, query: ZoekMetStraatHuisnummerEnGemeenteVanInschrijving
    ):
        return (
            self.http_client.post(_url_path, json=as_json(query)),
            ZoekMetStraatHuisnummerEnGemeenteVanInschrijvingResponse,
        )

    @operation("personen")
    def zoek_met_nummeraanduiding_identificatie(
        self, _url_path: str, *, query: ZoekMetNummeraanduidingIdentificatie
    ):
        return (
            self.http_client.post(_url_path, json=as_json(query)),
            ZoekMetNummeraanduidingIdentificatieResponse,
        )

    @operation("personen")
    def zoek_met_adresseerbaar_object_identificatie(
        self, _url_path: str, *, query: ZoekMetAdresseerbaarObjectIdentificatie
    ):
        """
        Search the persons registered at an adresseerbaar object - the results
        include their gezag.
        """
        return (
            self.http_client.post(_url_path, json=as_json(query)),
            ZoekMetAdresseerbaarObjectIdentificatieResponse,
        )
