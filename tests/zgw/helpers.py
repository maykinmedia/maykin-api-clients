"""
Helpers that set up the catalogue data the tests need.

The dates are fixed so the recorded cassettes keep matching.
"""

from dataclasses import dataclass
from datetime import date

from maykin_api_clients.contrib.zgw.catalogi import (
    INFORMATIEOBJECTTYPE_DETAIL,
    ZAAKTYPE_DETAIL,
    Catalogus,
    CatalogusParams,
    InformatieObjectType,
    InformatieObjectTypeCreate,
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
from maykin_api_clients.contrib.zgw.catalogi.common import (
    BrondatumArchiefprocedure,
    ReferentieProces,
)
from maykin_api_clients.contrib.zgw.client import CatalogiClient
from maykin_api_clients.contrib.zgw.common import uuid_from_url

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


def get_baseline_catalogus(client: CatalogiClient) -> Catalogus:
    """
    The catalogus the test stack is seeded with, see ``mac_test_services``.
    """
    catalogussen = client.Catalogus.list(params=CatalogusParams(domein="TEST")).results
    assert len(catalogussen) == 1
    return catalogussen[0]


def create_concept_zaaktype(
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
            doorlooptijd="P30D",
            opschorting_en_aanhouding_mogelijk=False,
            verlenging_mogelijk=False,
            publicatie_indicatie=False,
            referentieproces=ReferentieProces(naam="Test"),
            verantwoordelijke="Test",
            begin_geldigheid=VALID_FROM,
            versiedatum=VALID_FROM,
            selectielijst_procestype=SELECTIELIJST_PROCESTYPE,
        )
    )


def create_informatieobjecttype(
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
        uuid = uuid_from_url(
            client, informatieobjecttype.url, INFORMATIEOBJECTTYPE_DETAIL
        )
        informatieobjecttype = client.InformatieObjectType.publish(uuid=uuid)
    return informatieobjecttype


@dataclass
class PublishedZaakType:
    zaaktype: ZaakType
    statustypen: tuple[StatusType, StatusType, StatusType]
    resultaattype: ResultaatType
    roltype: RolType
    informatieobjecttype: InformatieObjectType


def create_published_zaaktype(
    client: CatalogiClient, catalogus: Catalogus | None = None
) -> PublishedZaakType:
    """
    A published case type with everything Open Zaak wants before publishing.
    """
    if catalogus is None:
        catalogus = get_baseline_catalogus(client)
    informatieobjecttype = create_informatieobjecttype(client, catalogus)
    zaaktype = create_concept_zaaktype(client, catalogus)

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
            archiefactietermijn="P10Y",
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
    uuid = uuid_from_url(client, zaaktype.url, ZAAKTYPE_DETAIL)
    zaaktype = client.ZaakType.publish(uuid=uuid)

    return PublishedZaakType(
        zaaktype=zaaktype,
        statustypen=statustypen,
        resultaattype=resultaattype,
        roltype=roltype,
        informatieobjecttype=informatieobjecttype,
    )
