"""
Helpers that set up the catalogue data the tests need.

The dates are fixed so the recorded cassettes keep matching.
"""

from dataclasses import dataclass
from datetime import date

from dateutil.relativedelta import relativedelta

from maykin_api_clients.contrib.zgw import CatalogiClient
from maykin_api_clients.contrib.zgw.catalogi import (
    BrondatumArchiefprocedure,
    Catalogus,
    InformatieObjectType,
    InformatieObjectTypeCreate,
    ReferentieProces,
    ResultaatType,
    ResultaatTypeCreate,
    RolType,
    RolTypeCreate,
    StatusType,
    StatusTypeCreate,
    ZaakType,
    ZaakTypeCreate,
    ZaakTypeInformatieObjectTypeCreate,
)

__all__ = [
    "RSIN",
    "VALID_FROM",
    "PublishedZaakType",
    "_create_concept_zaaktype",
    "_create_informatieobjecttype",
    "_create_published_zaaktype",
]

RSIN = "517439943"
VALID_FROM = date(2026, 1, 1)

SELECTIELIJST = "https://selectielijst.openzaak.nl/api/v1"
SELECTIELIJST_PROCESTYPE = (
    f"{SELECTIELIJST}/procestypen/e1b73b12-b2f6-4c4e-8929-94f84dd2a57d"
)
SELECTIELIJST_RESULTAAT = (
    f"{SELECTIELIJST}/resultaten/cc5ae4e3-a9e6-4386-bcee-46be4986a829"
)
RESULTAATTYPEOMSCHRIJVING_AFGEHANDELD = (
    f"{SELECTIELIJST}/resultaattypeomschrijvingen/7cb315fb-4f7b-4a43-aca1-e4522e4c73b3"
)


def _create_concept_zaaktype(
    client: CatalogiClient,
    catalogus: Catalogus,
    *,
    identificatie: str = "TEST-CASE-TYPE",
    omschrijving: str = "Test case type",
) -> ZaakType:
    return client.ZaakType.create(
        payload=ZaakTypeCreate(
            catalogus=catalogus.url,
            identificatie=identificatie,
            omschrijving=omschrijving,
            vertrouwelijkheidaanduiding="openbaar",
            doel="Testing",
            aanleiding="Testing",
            indicatie_intern_of_extern="extern",
            handeling_initiator="Aanvragen",
            onderwerp="Test",
            handeling_behandelaar="Behandelen",
            doorlooptijd=relativedelta(days=30),
            opschorting_en_aanhouding_mogelijk=False,
            verlenging_mogelijk=False,
            publicatie_indicatie=False,
            referentieproces=ReferentieProces(naam="Test"),
            verantwoordelijke="Test",
            begin_geldigheid=VALID_FROM,
            versiedatum=VALID_FROM,
            selectielijst_procestype=SELECTIELIJST_PROCESTYPE,
            producten_of_diensten=[],
            besluittypen=[],
            gerelateerde_zaaktypen=[],
        )
    )


def _create_informatieobjecttype(
    client: CatalogiClient,
    catalogus: Catalogus,
    *,
    omschrijving: str = "Attachment",
    publish: bool = True,
) -> InformatieObjectType:
    informatieobjecttype = client.InformatieObjectType.create(
        payload=InformatieObjectTypeCreate(
            catalogus=catalogus.url,
            omschrijving=omschrijving,
            vertrouwelijkheidaanduiding="openbaar",
            begin_geldigheid=VALID_FROM,
            informatieobjectcategorie="Attachment",
        )
    )
    if publish:
        informatieobjecttype = client.InformatieObjectType.publish(
            uuid=informatieobjecttype.uuid
        )
    return informatieobjecttype


@dataclass
class PublishedZaakType:
    zaaktype: ZaakType
    statustypen: tuple[StatusType, StatusType, StatusType]
    resultaattype: ResultaatType
    roltype: RolType
    informatieobjecttype: InformatieObjectType


def _create_published_zaaktype(
    client: CatalogiClient, catalogus: Catalogus
) -> PublishedZaakType:
    """
    A published case type with everything Open Zaak wants before publishing.
    """
    informatieobjecttype = _create_informatieobjecttype(client, catalogus)
    zaaktype = _create_concept_zaaktype(client, catalogus)

    client.ZaakTypeInformatieObjectType.create(
        payload=ZaakTypeInformatieObjectTypeCreate(
            zaaktype=zaaktype.url,
            informatieobjecttype=informatieobjecttype.url,
            volgnummer=1,
            richting="inkomend",
        )
    )
    statustypen = (
        client.StatusType.create(
            payload=StatusTypeCreate(
                zaaktype=zaaktype.url, omschrijving="Received", volgnummer=1
            )
        ),
        client.StatusType.create(
            payload=StatusTypeCreate(
                zaaktype=zaaktype.url, omschrijving="In progress", volgnummer=2
            )
        ),
        # final status: Open Zaak only accepts it once the case has a result
        client.StatusType.create(
            payload=StatusTypeCreate(
                zaaktype=zaaktype.url, omschrijving="Closed", volgnummer=3
            )
        ),
    )
    resultaattype = client.ResultaatType.create(
        payload=ResultaatTypeCreate(
            zaaktype=zaaktype.url,
            omschrijving="Handled",
            resultaattypeomschrijving=RESULTAATTYPEOMSCHRIJVING_AFGEHANDELD,
            selectielijstklasse=SELECTIELIJST_RESULTAAT,
            archiefnominatie="vernietigen",
            archiefactietermijn=relativedelta(years=10),
            brondatum_archiefprocedure=BrondatumArchiefprocedure(
                afleidingswijze="afgehandeld"
            ),
        )
    )
    roltype = client.RolType.create(
        payload=RolTypeCreate(
            zaaktype=zaaktype.url,
            omschrijving="Case handler",
            omschrijving_generiek="behandelaar",
        )
    )
    zaaktype = client.ZaakType.publish(uuid=zaaktype.uuid)

    return PublishedZaakType(
        zaaktype=zaaktype,
        statustypen=statustypen,
        resultaattype=resultaattype,
        roltype=roltype,
        informatieobjecttype=informatieobjecttype,
    )
