from ..common import ZGWSchemaStruct
from .typing import AardRelatie, Afleidingswijze


class ReferentieProces(ZGWSchemaStruct):
    naam: str
    link: str = ""


class ZaakTypenRelatie(ZGWSchemaStruct):
    zaaktype: str
    aard_relatie: AardRelatie
    toelichting: str = ""


class BronCatalogus(ZGWSchemaStruct):
    url: str
    domein: str
    rsin: str


class BronZaaktype(ZGWSchemaStruct):
    url: str
    identificatie: str
    omschrijving: str


class CheckListItem(ZGWSchemaStruct):
    itemnaam: str
    vraagstelling: str
    toelichting: str = ""
    verplicht: bool = False


class InformatieObjectTypeOmschrijvingGeneriek(ZGWSchemaStruct):
    informatieobjecttype_omschrijving_generiek: str
    definitie_informatieobjecttype_omschrijving_generiek: str
    herkomst_informatieobjecttype_omschrijving_generiek: str
    hierarchie_informatieobjecttype_omschrijving_generiek: str
    opmerking_informatieobjecttype_omschrijving_generiek: str = ""


class BrondatumArchiefprocedure(ZGWSchemaStruct):
    afleidingswijze: Afleidingswijze
    datumkenmerk: str = ""
    einddatum_bekend: bool = False
    objecttype: str = ""
    registratie: str = ""
    procestermijn: str | None = None  # ISO 8601 duration
