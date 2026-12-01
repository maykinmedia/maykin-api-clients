"""
The response shapes of ``POST /personen``.

All attributes are optional: the API only returns the fields that were requested with
``fields`` (plus the automatically provided ones), and leaves out data that doesn't
exist or isn't current.

The searches return a limited person (:class:`PersoonBeperkt`), except for
:class:`~.queries.RaadpleegMetBurgerservicenummer`, which returns the full
:class:`Persoon`.
"""

from collections.abc import Sequence
from typing import Literal

import msgspec

from maykin_api_clients.core import UNSET, UnsetType

from .common import BRPStruct, Datum, InOnderzoek, Waardetabel

#
# Naam
#


class AdellijkeTitelPredicaat(Waardetabel):
    soort: Literal["titel", "predicaat"] | UnsetType = UNSET


class NaamInOnderzoek(InOnderzoek):
    voornamen: bool | UnsetType = UNSET
    adellijke_titel_predicaat: bool | UnsetType = UNSET
    voorvoegsel: bool | UnsetType = UNSET
    geslachtsnaam: bool | UnsetType = UNSET
    voorletters: bool | UnsetType = UNSET


class NaamPersoonInOnderzoekBeperkt(NaamInOnderzoek):
    volledige_naam: bool | UnsetType = UNSET


class NaamPersoonInOnderzoek(NaamPersoonInOnderzoekBeperkt):
    aanduiding_naamgebruik: bool | UnsetType = UNSET


class NaamBasis(BRPStruct):
    voornamen: str | UnsetType = UNSET
    adellijke_titel_predicaat: AdellijkeTitelPredicaat | UnsetType = UNSET
    voorvoegsel: str | UnsetType = UNSET
    geslachtsnaam: str | UnsetType = UNSET
    voorletters: str | UnsetType = UNSET
    volledige_naam: str | UnsetType = UNSET


class NaamPersoonBeperkt(NaamBasis):
    in_onderzoek: NaamPersoonInOnderzoekBeperkt | UnsetType = UNSET


class NaamPersoon(NaamBasis):
    aanduiding_naamgebruik: Waardetabel | UnsetType = UNSET
    in_onderzoek: NaamPersoonInOnderzoek | UnsetType = UNSET


class NaamGerelateerde(BRPStruct):
    """
    The name of a related person (kind, ouder, partner).
    """

    voornamen: str | UnsetType = UNSET
    adellijke_titel_predicaat: AdellijkeTitelPredicaat | UnsetType = UNSET
    voorvoegsel: str | UnsetType = UNSET
    geslachtsnaam: str | UnsetType = UNSET
    voorletters: str | UnsetType = UNSET
    in_onderzoek: NaamInOnderzoek | UnsetType = UNSET


class NaamVolledigeNaam(BRPStruct):
    volledige_naam: str | UnsetType = UNSET


#
# Geboorte & overlijden
#


class GeboorteInOnderzoekBeperkt(InOnderzoek):
    datum: bool | UnsetType = UNSET


class DatumLandPlaatsInOnderzoek(InOnderzoek):
    """
    Shared by GeboorteInOnderzoek, OverlijdenInOnderzoek and
    AangaanHuwelijkPartnerschapInOnderzoek, which are identical in the spec.
    """

    datum: bool | UnsetType = UNSET
    land: bool | UnsetType = UNSET
    plaats: bool | UnsetType = UNSET


class GeboorteBeperkt(BRPStruct):
    datum: Datum | UnsetType = UNSET
    in_onderzoek: GeboorteInOnderzoekBeperkt | UnsetType = UNSET


class Geboorte(BRPStruct):
    datum: Datum | UnsetType = UNSET
    land: Waardetabel | UnsetType = UNSET
    plaats: Waardetabel | UnsetType = UNSET
    in_onderzoek: DatumLandPlaatsInOnderzoek | UnsetType = UNSET


class Overlijden(BRPStruct):
    datum: Datum | UnsetType = UNSET
    land: Waardetabel | UnsetType = UNSET
    plaats: Waardetabel | UnsetType = UNSET
    in_onderzoek: DatumLandPlaatsInOnderzoek | UnsetType = UNSET


#
# Nationaliteit (tagged union)
#


class NationaliteitInOnderzoek(InOnderzoek):
    """
    Shared by all nationaliteit variants - identical in the spec, except for the
    additional ``nationaliteit`` indication of a known nationaliteit.
    """

    type: bool | UnsetType = UNSET
    reden_opname: bool | UnsetType = UNSET
    nationaliteit: bool | UnsetType = UNSET  # only for NationaliteitBekend


class AbstractNationaliteit(BRPStruct, tag_field="type"):
    reden_opname: Waardetabel | UnsetType = UNSET
    datum_ingang_geldigheid: Datum | UnsetType = UNSET
    in_onderzoek: NationaliteitInOnderzoek | UnsetType = UNSET


class NationaliteitBekend(AbstractNationaliteit, tag="Nationaliteit"):
    nationaliteit: Waardetabel | UnsetType = UNSET


class BehandeldAlsNederlander(AbstractNationaliteit, tag="BehandeldAlsNederlander"):
    pass


class VastgesteldNietNederlander(
    AbstractNationaliteit, tag="VastgesteldNietNederlander"
):
    pass


class Staatloos(AbstractNationaliteit, tag="Staatloos"):
    pass


class NationaliteitOnbekend(AbstractNationaliteit, tag="NationaliteitOnbekend"):
    pass


Nationaliteit = (
    NationaliteitBekend
    | BehandeldAlsNederlander
    | VastgesteldNietNederlander
    | Staatloos
    | NationaliteitOnbekend
)


#
# Verblijfplaats (tagged union)
#


class VerblijfplaatsInOnderzoek(InOnderzoek):
    """
    Shared by the verblijfplaats variants - the spec defines one per variant, with
    the variant specific attributes noted below.
    """

    type: bool | UnsetType = UNSET
    datum_van: bool | UnsetType = UNSET
    datum_ingang_geldigheid: bool | UnsetType = UNSET  # deprecated
    functie_adres: bool | UnsetType = UNSET  # Adres and Locatie
    nummeraanduiding_identificatie: bool | UnsetType = UNSET  # Adres
    adresseerbaar_object_identificatie: bool | UnsetType = UNSET  # Adres


class VerblijfadresBinnenlandInOnderzoek(InOnderzoek):
    aanduiding_bij_huisnummer: bool | UnsetType = UNSET
    huisletter: bool | UnsetType = UNSET
    huisnummer: bool | UnsetType = UNSET
    huisnummertoevoeging: bool | UnsetType = UNSET
    officiele_straatnaam: bool | UnsetType = UNSET
    postcode: bool | UnsetType = UNSET
    korte_straatnaam: bool | UnsetType = UNSET
    woonplaats: bool | UnsetType = UNSET


class VerblijfadresBinnenland(BRPStruct):
    officiele_straatnaam: str | UnsetType = UNSET
    korte_straatnaam: str | UnsetType = UNSET
    huisnummer: int | UnsetType = UNSET
    huisletter: str | UnsetType = UNSET
    huisnummertoevoeging: str | UnsetType = UNSET
    aanduiding_bij_huisnummer: Waardetabel | UnsetType = UNSET
    postcode: str | UnsetType = UNSET
    woonplaats: str | UnsetType = UNSET
    in_onderzoek: VerblijfadresBinnenlandInOnderzoek | UnsetType = UNSET


class VerblijfadresBuitenlandInOnderzoek(InOnderzoek):
    regel1: bool | UnsetType = UNSET
    regel2: bool | UnsetType = UNSET
    regel3: bool | UnsetType = UNSET
    land: bool | UnsetType = UNSET


class VerblijfadresBuitenland(BRPStruct):
    regel1: str | UnsetType = UNSET
    regel2: str | UnsetType = UNSET
    regel3: str | UnsetType = UNSET
    land: Waardetabel | UnsetType = UNSET
    in_onderzoek: VerblijfadresBuitenlandInOnderzoek | UnsetType = UNSET


class VerblijfadresLocatieInOnderzoek(InOnderzoek):
    locatiebeschrijving: bool | UnsetType = UNSET


class VerblijfadresLocatie(BRPStruct):
    locatiebeschrijving: str | UnsetType = UNSET
    in_onderzoek: VerblijfadresLocatieInOnderzoek | UnsetType = UNSET


class AbstractVerblijfplaats(BRPStruct, tag_field="type"):
    datum_ingang_geldigheid: Datum | UnsetType = UNSET  # deprecated
    in_onderzoek: VerblijfplaatsInOnderzoek | UnsetType = UNSET


class Adres(AbstractVerblijfplaats, tag="Adres"):
    verblijfadres: VerblijfadresBinnenland | UnsetType = UNSET
    functie_adres: Waardetabel | UnsetType = UNSET
    adresseerbaar_object_identificatie: str | UnsetType = UNSET  # 16 digits
    nummeraanduiding_identificatie: str | UnsetType = UNSET  # 16 digits
    datum_van: Datum | UnsetType = UNSET
    indicatie_vastgesteld_verblijft_niet_op_adres: bool | UnsetType = UNSET


class VerblijfplaatsBuitenland(AbstractVerblijfplaats, tag="VerblijfplaatsBuitenland"):
    verblijfadres: VerblijfadresBuitenland | UnsetType = UNSET
    datum_van: Datum | UnsetType = UNSET


class VerblijfplaatsOnbekend(AbstractVerblijfplaats, tag="VerblijfplaatsOnbekend"):
    datum_van: Datum | UnsetType = UNSET


class Locatie(AbstractVerblijfplaats, tag="Locatie"):
    verblijfadres: VerblijfadresLocatie | UnsetType = UNSET
    functie_adres: Waardetabel | UnsetType = UNSET
    datum_van: Datum | UnsetType = UNSET
    indicatie_vastgesteld_verblijft_niet_op_adres: bool | UnsetType = UNSET


Verblijfplaats = Adres | VerblijfplaatsBuitenland | VerblijfplaatsOnbekend | Locatie


#
# Adressering
#


class AdresseringInOnderzoekBeperkt(BRPStruct):
    adresregel1: bool | UnsetType = UNSET
    adresregel2: bool | UnsetType = UNSET
    adresregel3: bool | UnsetType = UNSET
    land: bool | UnsetType = UNSET
    datum_ingang_onderzoek_verblijfplaats: Datum | UnsetType = UNSET


class AdresseringInOnderzoek(AdresseringInOnderzoekBeperkt):
    aanhef: bool | UnsetType = UNSET
    aanschrijfwijze: bool | UnsetType = UNSET
    gebruik_in_lopende_tekst: bool | UnsetType = UNSET
    datum_ingang_onderzoek_persoon: Datum | UnsetType = UNSET
    datum_ingang_onderzoek_partner: Datum | UnsetType = UNSET


class AdresseringBasis(BRPStruct):
    adresregel1: str | UnsetType = UNSET
    adresregel2: str | UnsetType = UNSET
    adresregel3: str | UnsetType = UNSET
    land: Waardetabel | UnsetType = UNSET
    indicatie_vastgesteld_verblijft_niet_op_adres: bool | UnsetType = UNSET


class AdresseringBeperkt(AdresseringBasis):
    in_onderzoek: AdresseringInOnderzoekBeperkt | UnsetType = UNSET


class Aanschrijfwijze(BRPStruct):
    naam: str | UnsetType = UNSET
    aanspreekvorm: str | UnsetType = UNSET


class Adressering(AdresseringBasis):
    aanhef: str | UnsetType = UNSET
    aanschrijfwijze: Aanschrijfwijze | UnsetType = UNSET
    gebruik_in_lopende_tekst: str | UnsetType = UNSET
    in_onderzoek: AdresseringInOnderzoek | UnsetType = UNSET


#
# Gezag (tagged unions)
#


class Minderjarige(BRPStruct):
    burgerservicenummer: str
    naam: NaamVolledigeNaam | UnsetType = UNSET
    leeftijd: int | UnsetType = UNSET


class GezagOuder(BRPStruct):
    naam: NaamVolledigeNaam
    burgerservicenummer: str | UnsetType = UNSET


class AbstractDerde(BRPStruct, tag_field="type"):
    pass


class BekendeDerde(AbstractDerde, tag="BekendeDerde"):
    burgerservicenummer: str | UnsetType = UNSET
    naam: NaamVolledigeNaam | UnsetType = UNSET


class OnbekendeDerde(AbstractDerde, tag="OnbekendeDerde"):
    pass


Derde = BekendeDerde | OnbekendeDerde


class AbstractGezagsrelatie(BRPStruct, tag_field="type"):
    minderjarige: Minderjarige
    in_onderzoek: bool | UnsetType = UNSET


class GezamenlijkOuderlijkGezag(AbstractGezagsrelatie, tag="GezamenlijkOuderlijkGezag"):
    ouders: Sequence[GezagOuder] | UnsetType = UNSET  # exactly 2


class EenhoofdigOuderlijkGezag(AbstractGezagsrelatie, tag="EenhoofdigOuderlijkGezag"):
    ouder: GezagOuder | UnsetType = UNSET


class GezamenlijkGezag(AbstractGezagsrelatie, tag="GezamenlijkGezag"):
    ouder: GezagOuder | UnsetType = UNSET
    derde: Derde | UnsetType = UNSET


class Voogdij(AbstractGezagsrelatie, tag="Voogdij"):
    derden: Sequence[BekendeDerde] | UnsetType = UNSET  # 0-2


class TijdelijkGeenGezag(AbstractGezagsrelatie, tag="TijdelijkGeenGezag"):
    toelichting: str


class GezagNietTeBepalen(AbstractGezagsrelatie, tag="GezagNietTeBepalen"):
    toelichting: str


Gezagsrelatie = (
    GezamenlijkOuderlijkGezag
    | EenhoofdigOuderlijkGezag
    | GezamenlijkGezag
    | Voogdij
    | TijdelijkGeenGezag
    | GezagNietTeBepalen
)


#
# Related persons
#


class KindInOnderzoek(InOnderzoek):
    burgerservicenummer: bool | UnsetType = UNSET


class Kind(BRPStruct):
    burgerservicenummer: str | UnsetType = UNSET
    naam: NaamGerelateerde | UnsetType = UNSET
    geboorte: Geboorte | UnsetType = UNSET
    in_onderzoek: KindInOnderzoek | UnsetType = UNSET


class OuderInOnderzoek(InOnderzoek):
    burgerservicenummer: bool | UnsetType = UNSET
    datum_ingang_familierechtelijke_betrekking: bool | UnsetType = UNSET
    geslacht: bool | UnsetType = UNSET


class Ouder(BRPStruct):
    burgerservicenummer: str | UnsetType = UNSET
    geslacht: Waardetabel | UnsetType = UNSET
    ouder_aanduiding: str | UnsetType = UNSET  # "1" or "2"
    datum_ingang_familierechtelijke_betrekking: Datum | UnsetType = UNSET
    naam: NaamGerelateerde | UnsetType = UNSET
    geboorte: Geboorte | UnsetType = UNSET
    in_onderzoek: OuderInOnderzoek | UnsetType = UNSET


class PartnerInOnderzoek(InOnderzoek):
    burgerservicenummer: bool | UnsetType = UNSET
    geslacht: bool | UnsetType = UNSET
    soort_verbintenis: bool | UnsetType = UNSET


class AangaanHuwelijkPartnerschap(BRPStruct):
    datum: Datum | UnsetType = UNSET
    land: Waardetabel | UnsetType = UNSET
    plaats: Waardetabel | UnsetType = UNSET
    in_onderzoek: DatumLandPlaatsInOnderzoek | UnsetType = UNSET


class OntbindingHuwelijkPartnerschapInOnderzoek(InOnderzoek):
    datum: bool | UnsetType = UNSET


class OntbindingHuwelijkPartnerschap(BRPStruct):
    datum: Datum | UnsetType = UNSET
    in_onderzoek: OntbindingHuwelijkPartnerschapInOnderzoek | UnsetType = UNSET


class Partner(BRPStruct):
    burgerservicenummer: str | UnsetType = UNSET
    geslacht: Waardetabel | UnsetType = UNSET
    soort_verbintenis: Waardetabel | UnsetType = UNSET
    naam: NaamGerelateerde | UnsetType = UNSET
    geboorte: Geboorte | UnsetType = UNSET
    in_onderzoek: PartnerInOnderzoek | UnsetType = UNSET
    aangaan_huwelijk_partnerschap: AangaanHuwelijkPartnerschap | UnsetType = UNSET
    ontbinding_huwelijk_partnerschap: OntbindingHuwelijkPartnerschap | UnsetType = UNSET


#
# Other components of a persoon
#


class OpschortingBijhouding(BRPStruct):
    reden: Waardetabel | UnsetType = UNSET
    datum: Datum | UnsetType = UNSET


class RniDeelnemer(BRPStruct):
    deelnemer: Waardetabel | UnsetType = UNSET
    omschrijving_verdrag: str | UnsetType = UNSET
    categorie: str | UnsetType = UNSET


class Verificatie(BRPStruct):
    datum: Datum | UnsetType = UNSET
    omschrijving: str | UnsetType = UNSET


class UitsluitingKiesrecht(BRPStruct):
    uitgesloten_van_kiesrecht: bool | UnsetType = UNSET
    einddatum: Datum | UnsetType = UNSET


class EuropeesKiesrecht(BRPStruct):
    aanduiding: Waardetabel | UnsetType = UNSET
    einddatum_uitsluiting: Datum | UnsetType = UNSET


class ImmigratieInOnderzoek(InOnderzoek):
    datum_vestiging_in_nederland: bool | UnsetType = UNSET
    land_vanwaar_ingeschreven: bool | UnsetType = UNSET
    vanuit_verblijfplaats_onbekend: bool | UnsetType = UNSET
    indicatie_vestiging_vanuit_buitenland: bool | UnsetType = UNSET


class Immigratie(BRPStruct):
    land_vanwaar_ingeschreven: Waardetabel | UnsetType = UNSET
    datum_vestiging_in_nederland: Datum | UnsetType = UNSET
    vanuit_verblijfplaats_onbekend: bool | UnsetType = UNSET
    indicatie_vestiging_vanuit_buitenland: bool | UnsetType = UNSET
    in_onderzoek: ImmigratieInOnderzoek | UnsetType = UNSET


class VerblijfstitelInOnderzoek(InOnderzoek):
    aanduiding: bool | UnsetType = UNSET
    datum_einde: bool | UnsetType = UNSET
    datum_ingang: bool | UnsetType = UNSET


class Verblijfstitel(BRPStruct):
    aanduiding: Waardetabel | UnsetType = UNSET
    datum_einde: Datum | UnsetType = UNSET
    datum_ingang: Datum | UnsetType = UNSET
    in_onderzoek: VerblijfstitelInOnderzoek | UnsetType = UNSET


#
# Persoon
#


class PersoonInOnderzoekBeperkt(BRPStruct):
    datum_ingang_onderzoek_persoon: Datum | UnsetType = UNSET
    burgerservicenummer: bool | UnsetType = UNSET
    geslacht: bool | UnsetType = UNSET
    leeftijd: bool | UnsetType = UNSET


class PersoonInOnderzoek(PersoonInOnderzoekBeperkt):
    datum_ingang_onderzoek_gemeente: Datum | UnsetType = UNSET
    datum_ingang_onderzoek_gezag: Datum | UnsetType = UNSET
    gemeente_van_inschrijving: bool | UnsetType = UNSET
    datum_inschrijving_in_gemeente: bool | UnsetType = UNSET
    indicatie_curatele_register: bool | UnsetType = UNSET
    indicatie_gezag_minderjarige: bool | UnsetType = UNSET  # deprecated


class PersoonBeperkt(BRPStruct):
    """
    The limited person data returned by the searches.
    """

    burgerservicenummer: str | UnsetType = UNSET  # 9 digits
    geboorte: GeboorteBeperkt | UnsetType = UNSET
    geheimhouding_persoonsgegevens: bool | UnsetType = UNSET
    geslacht: Waardetabel | UnsetType = UNSET
    in_onderzoek: PersoonInOnderzoekBeperkt | UnsetType = UNSET
    leeftijd: int | UnsetType = UNSET
    naam: NaamPersoonBeperkt | UnsetType = UNSET
    opschorting_bijhouding: OpschortingBijhouding | UnsetType = UNSET
    adressering: AdresseringBeperkt | UnsetType = UNSET
    rni: Sequence[RniDeelnemer] | UnsetType = UNSET
    verificatie: Verificatie | UnsetType = UNSET


class GezagPersoonBeperkt(PersoonBeperkt):
    gezag: Sequence[Gezagsrelatie] | UnsetType = UNSET


class Persoon(BRPStruct):
    """
    The full person data, returned when looking up persons by BSN
    (:class:`~.queries.RaadpleegMetBurgerservicenummer`).
    """

    a_nummer: str | UnsetType = UNSET  # 10 digits
    burgerservicenummer: str | UnsetType = UNSET  # 9 digits
    # the abbreviation is upper case, which the camel case renaming can't express
    # FIXME: core doesn't expose a ``field`` helper, so this leaks msgspec into contrib
    datum_eerste_inschrijving_gba: Datum | UnsetType = msgspec.field(
        default=UNSET, name="datumEersteInschrijvingGBA"
    )
    geheimhouding_persoonsgegevens: bool | UnsetType = UNSET
    geslacht: Waardetabel | UnsetType = UNSET
    in_onderzoek: PersoonInOnderzoek | UnsetType = UNSET
    uitsluiting_kiesrecht: UitsluitingKiesrecht | UnsetType = UNSET
    europees_kiesrecht: EuropeesKiesrecht | UnsetType = UNSET
    leeftijd: int | UnsetType = UNSET
    naam: NaamPersoon | UnsetType = UNSET
    nationaliteiten: Sequence[Nationaliteit] | UnsetType = UNSET
    geboorte: Geboorte | UnsetType = UNSET
    opschorting_bijhouding: OpschortingBijhouding | UnsetType = UNSET
    overlijden: Overlijden | UnsetType = UNSET
    verblijfplaats: Verblijfplaats | UnsetType = UNSET
    immigratie: Immigratie | UnsetType = UNSET
    gemeente_van_inschrijving: Waardetabel | UnsetType = UNSET
    datum_inschrijving_in_gemeente: Datum | UnsetType = UNSET
    adressering: Adressering | UnsetType = UNSET
    indicatie_curatele_register: bool | UnsetType = UNSET
    indicatie_gezag_minderjarige: Waardetabel | UnsetType = UNSET  # deprecated
    gezag: Sequence[Gezagsrelatie] | UnsetType = UNSET
    verblijfstitel: Verblijfstitel | UnsetType = UNSET
    kinderen: Sequence[Kind] | UnsetType = UNSET
    ouders: Sequence[Ouder] | UnsetType = UNSET
    partners: Sequence[Partner] | UnsetType = UNSET
    rni: Sequence[RniDeelnemer] | UnsetType = UNSET
    verificatie: Verificatie | UnsetType = UNSET


#
# Responses - one per query type, tagged with the query type
#


class BasePersonenQueryResponse(BRPStruct, tag_field="type"):
    pass


class RaadpleegMetBurgerservicenummerResponse(
    BasePersonenQueryResponse, tag="RaadpleegMetBurgerservicenummer"
):
    personen: Sequence[Persoon] | UnsetType = UNSET


class ZoekMetGeslachtsnaamEnGeboortedatumResponse(
    BasePersonenQueryResponse, tag="ZoekMetGeslachtsnaamEnGeboortedatum"
):
    personen: Sequence[PersoonBeperkt] | UnsetType = UNSET


class ZoekMetNaamEnGemeenteVanInschrijvingResponse(
    BasePersonenQueryResponse, tag="ZoekMetNaamEnGemeenteVanInschrijving"
):
    personen: Sequence[PersoonBeperkt] | UnsetType = UNSET


class ZoekMetPostcodeEnHuisnummerResponse(
    BasePersonenQueryResponse, tag="ZoekMetPostcodeEnHuisnummer"
):
    personen: Sequence[PersoonBeperkt] | UnsetType = UNSET


class ZoekMetStraatHuisnummerEnGemeenteVanInschrijvingResponse(
    BasePersonenQueryResponse, tag="ZoekMetStraatHuisnummerEnGemeenteVanInschrijving"
):
    personen: Sequence[PersoonBeperkt] | UnsetType = UNSET


class ZoekMetNummeraanduidingIdentificatieResponse(
    BasePersonenQueryResponse, tag="ZoekMetNummeraanduidingIdentificatie"
):
    personen: Sequence[PersoonBeperkt] | UnsetType = UNSET


class ZoekMetAdresseerbaarObjectIdentificatieResponse(
    BasePersonenQueryResponse, tag="ZoekMetAdresseerbaarObjectIdentificatie"
):
    personen: Sequence[GezagPersoonBeperkt] | UnsetType = UNSET
