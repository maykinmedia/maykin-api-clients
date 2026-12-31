from datetime import date

import pytest

from maykin_api_clients.contrib.kvk import PartialDate
from maykin_api_clients.contrib.kvk.common import MaterieleRegistratie


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("20120115", PartialDate(year=2012, month=1, day=15)),
        ("20120100", PartialDate(year=2012, month=1)),
        ("20120000", PartialDate(year=2012)),
    ],
)
def test_parse(value: str, expected: PartialDate):
    parsed = PartialDate.parse(value)

    assert parsed == expected
    assert str(parsed) == value


@pytest.mark.parametrize(
    "value",
    [
        "2012011",  # too short
        "2012-01-15",  # ISO-8601
        "20120115\n",  # trailing newline
        "20120015",  # day without month
        "20121301",  # invalid month
        "20120230",  # invalid day
        "00000000",  # unknown year
        "２０１２０１１５",  # non-ASCII digits
    ],
)
def test_parse_invalid(value: str):
    with pytest.raises(ValueError):
        PartialDate.parse(value)


def test_complete_date():
    partial = PartialDate.parse("20120115")

    assert partial.is_complete
    assert partial.as_date() == date(2012, 1, 15)
    assert partial.earliest() == partial.latest() == date(2012, 1, 15)


@pytest.mark.parametrize(
    ("value", "earliest", "latest"),
    [
        ("20120200", date(2012, 2, 1), date(2012, 2, 29)),  # leap year
        ("20130200", date(2013, 2, 1), date(2013, 2, 28)),
        ("20120000", date(2012, 1, 1), date(2012, 12, 31)),
    ],
)
def test_incomplete_date(value: str, earliest: date, latest: date):
    partial = PartialDate.parse(value)

    assert not partial.is_complete
    assert partial.as_date() is None
    assert partial.earliest() == earliest
    assert partial.latest() == latest


def test_materiele_registratie_properties():
    registratie = MaterieleRegistratie(datum_aanvang="20120100")

    assert registratie.aanvang == PartialDate(year=2012, month=1)
    assert registratie.einde is None
