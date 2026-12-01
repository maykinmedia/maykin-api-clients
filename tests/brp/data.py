"""
Test persons from the BRP proefomgeving test set, see
``specs/brp/20261101_Testset_persoonslijsten_proefomgeving_BRPV.ods`` (sheet
``inhoud_PL``). The test ids double as cassette names.
"""

from datetime import date

import pytest

from maykin_api_clients.contrib.brp import BadRequestFoutbericht
from maykin_api_clients.contrib.brp.common import InvalidParam

# alleenwonend (Lg01_716) - also used as the subject of the searches
BSN_ALLEENWONEND = "999993653"

BSN_GEHUWD_MET_KINDEREN = "999998778"  # Lg01_001
BSN_OVERLEDEN = "999998353"  # Lg01_004
BSN_GEBOORTEDATUM_ONBEKEND = "999994220"  # Lg01_304
BSN_RNI_STAATLOOS = "999991504"  # Lg01_285
BSN_BEHANDELD_ALS_NEDERLANDER = "999994098"  # Lg01_446
BSN_VASTGESTELD_NIET_NEDERLANDER = "999994748"  # Lg01_608
BSN_GEEMIGREERD = "999998754"  # Lg01_044
BSN_LOCATIEBESCHRIJVING = "999997002"  # Lg01_862
BSN_ONDER_VOOGDIJ = "999998572"  # Lg01_026
BSN_ONDER_CURATELE = "999998596"  # Lg01_029
BSN_GEHEIMHOUDING = "999993458"  # Lg01_296
BSN_VOORLOOPNUL = "000009866"  # Lg01_582
BSN_GEBOORTEJAAR_BEKEND = "999995844"  # Lg01_776
BSN_GEBOORTEJAAR_EN_MAAND_BEKEND = "999995856"  # Lg01_777
BSN_IN_ONDERZOEK = "999970008"  # Lg01_134
BSN_ADELLIJKE_TITEL = "999994037"  # Lg01_559
BSN_ADELLIJK_PREDICAAT = "999995029"  # Lg01_525
BSN_GESCHEIDEN = "999998626"  # Lg01_032
BSN_NATIONALITEIT_ONBEKEND = "999993367"  # Lg01_722
# minderjarige moeder (Lg01_173): eenhoofdig ouderlijk gezag over one child and
# gezamenlijk gezag with an onbekende derde over the other
BSN_MINDERJARIGE_MOEDER = "999970094"
BSN_ONDER_GEZAG_DERDE = "999998961"  # Lg01_057
BSN_EUROPEES_KIESRECHT = "999990081"  # Lg01_305
BSN_UITGESLOTEN_VAN_KIESRECHT = "999991929"  # Lg01_635
BSN_VERBLIJFSTITEL = "999992399"  # Lg01_336

TEST_PERSONEN = [
    pytest.param(BSN_ALLEENWONEND, id="alleenwonend"),
    pytest.param(BSN_GEHUWD_MET_KINDEREN, id="gehuwd-met-kinderen"),
    pytest.param(BSN_OVERLEDEN, id="overleden"),
    pytest.param(BSN_GEBOORTEDATUM_ONBEKEND, id="geboortedatum-onbekend"),
    pytest.param(BSN_RNI_STAATLOOS, id="rni-staatloos"),
    pytest.param(BSN_BEHANDELD_ALS_NEDERLANDER, id="behandeld-als-nederlander"),
    pytest.param(BSN_VASTGESTELD_NIET_NEDERLANDER, id="vastgesteld-niet-nederlander"),
    pytest.param(BSN_GEEMIGREERD, id="geemigreerd"),
    pytest.param(BSN_LOCATIEBESCHRIJVING, id="locatiebeschrijving"),
    pytest.param(BSN_ONDER_VOOGDIJ, id="onder-voogdij"),
    pytest.param(BSN_ONDER_CURATELE, id="onder-curatele"),
    pytest.param(BSN_GEHEIMHOUDING, id="geheimhouding"),
    pytest.param(BSN_VOORLOOPNUL, id="voorloopnul"),
    pytest.param(BSN_GEBOORTEJAAR_BEKEND, id="geboortejaar-bekend"),
    pytest.param(BSN_GEBOORTEJAAR_EN_MAAND_BEKEND, id="geboortejaar-en-maand-bekend"),
    pytest.param(BSN_IN_ONDERZOEK, id="in-onderzoek"),
    pytest.param(BSN_ADELLIJKE_TITEL, id="adellijke-titel"),
    pytest.param(BSN_ADELLIJK_PREDICAAT, id="adellijk-predicaat"),
    pytest.param(BSN_GESCHEIDEN, id="gescheiden"),
    pytest.param(BSN_NATIONALITEIT_ONBEKEND, id="nationaliteit-onbekend"),
    pytest.param(BSN_MINDERJARIGE_MOEDER, id="minderjarige-moeder"),
    pytest.param(BSN_ONDER_GEZAG_DERDE, id="onder-gezag-derde"),
    pytest.param(BSN_EUROPEES_KIESRECHT, id="europees-kiesrecht"),
    pytest.param(BSN_UITGESLOTEN_VAN_KIESRECHT, id="uitgesloten-van-kiesrecht"),
    pytest.param(BSN_VERBLIJFSTITEL, id="verblijfstitel"),
]

#
# Search data of the test persons, as served by the mock
#

# alleenwonend: Suzanne Moulin, Boterdiep 31 Rotterdam
ALLEENWONEND_VOORNAMEN = "Suzanne"
ALLEENWONEND_GESLACHTSNAAM = "Moulin"
ALLEENWONEND_GEBOORTEDATUM = date(1985, 12, 1)
ALLEENWONEND_GEMEENTE = "0599"
ALLEENWONEND_STRAAT = "Boterdiep"
ALLEENWONEND_HUISNUMMER = 31
ALLEENWONEND_POSTCODE = "3077AW"

# Turfmarkt 1 Den Haag: address of the gehuwd-met-kinderen persoon (and family), and
# of their overleden child
TURFMARKT_POSTCODE = "2511CA"
TURFMARKT_HUISNUMMER = 1
TURFMARKT_NUMMERAANDUIDING = "0518200000583526"
TURFMARKT_ADRESSEERBAAR_OBJECT = "0518010000583527"

OVERLEDEN_GESLACHTSNAAM = "Arendsen"
OVERLEDEN_GEBOORTEDATUM = date(2015, 12, 1)

# adellijk predicaat: Petronella van Brest naar Kempen
PREDICAAT_VOORVOEGSEL = "van"
PREDICAAT_GESLACHTSNAAM = "Brest naar Kempen"
PREDICAAT_GEBOORTEDATUM = date(1988, 4, 25)

# the fields a search can return (a PersoonBeperkt)
ZOEK_FIELDS = [
    "burgerservicenummer",
    "geslacht",
    "leeftijd",
    "naam.voornamen",
    "naam.voorvoegsel",
    "naam.geslachtsnaam",
    "naam.volledigeNaam",
    "geboorte.datum",
    "adressering.adresregel1",
    "adressering.adresregel2",
]

# (almost) everything a full persoon can contain, to exercise the decoding
ALL_FIELDS = [
    "aNummer",
    "burgerservicenummer",
    "datumEersteInschrijvingGBA",
    "geslacht",
    "leeftijd",
    "naam",
    "geboorte",
    "overlijden",
    "nationaliteiten",
    "verblijfplaats",
    "immigratie",
    "gemeenteVanInschrijving",
    "datumInschrijvingInGemeente",
    "adressering",
    "indicatieCurateleRegister",
    "gezag",
    "verblijfstitel",
    "uitsluitingKiesrecht",
    "europeesKiesrecht",
    "kinderen",
    "ouders",
    "partners",
]


def params_validation_error_factory(
    *invalid_params: InvalidParam,
) -> BadRequestFoutbericht:
    """
    The error body the API returns (with a 400) for invalid query parameters.
    """
    names = ", ".join(str(param.name) for param in invalid_params)
    return BadRequestFoutbericht(
        type="https://datatracker.ietf.org/doc/html/rfc7231#section-6.5.1",
        title="Een of meerdere parameters zijn niet correct.",
        status=400,
        detail=f"De foutieve parameter(s) zijn: {names}.",
        instance="/haalcentraal/api/brp/personen",
        code="paramsValidation",
        invalid_params=list(invalid_params),
    )
