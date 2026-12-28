"""
Extensions and examples taken from https://www.ietf.org/archive/id/draft-tsai-duration-00.html
"""

from typing import Literal

import pytest
from dateutil.relativedelta import relativedelta
from hypothesis import assume, example, given, strategies as st

from maykin_api_clients.core.durations import (
    parse_iso8601_duration,
    serialize_to_iso8601_duration,
)

duration_part = st.one_of(
    [
        st.floats(
            min_value=-200, max_value=200, allow_infinity=False, allow_nan=False
        ).map(lambda x: round(x, 3)),
        st.integers(min_value=-104, max_value=105),
    ]
)


@given(
    # non-integer values are not supported in dateutil relativedelta
    years=st.integers(min_value=-104, max_value=105),
    # non-integer values are not supported in dateutil relativedelta
    months=st.integers(min_value=-104, max_value=105),
    days=duration_part,
    hours=duration_part,
    minutes=duration_part,
    seconds=duration_part,
    microseconds=duration_part,
    decimal_separator=...,
    omit_zero=...,
    total_width=...,
)
def test_parse_non_week_durations(
    years: int,
    months: int,
    days: float,
    hours: float,
    minutes: float,
    seconds: float,
    microseconds: float,
    decimal_separator: Literal[".", ","],
    omit_zero: bool,
    total_width: Literal[0, 1, 2, 3],
):
    assume(years or months or days or hours or minutes or seconds or not omit_zero)
    bits: list[str] = []
    for value, marker in zip(
        (years, months, days, None, hours, minutes, seconds),
        ("Y", "M", "D", "T", "H", "M", "S"),
        strict=True,
    ):
        if marker == "T":
            bits.append("T")
            continue

        assert value is not None
        if marker == "S":
            value += microseconds / 1e6

        if value == 0 and omit_zero:
            continue

        if (int_value := int(value)) == value:
            value = int_value
        if marker == "S":
            formatted_value = f"{value:.6f}".replace(".", decimal_separator)
        else:
            formatted_value = f"{value:0{total_width}}".replace(".", decimal_separator)
        bits.append(f"{formatted_value}{marker}")

    # the time designator may not be the last character
    duration_str = f"P{''.join(bits).removesuffix('T')}"

    delta = parse_iso8601_duration(duration_str)

    # test roundtrip
    assert parse_iso8601_duration(serialize_to_iso8601_duration(delta)) == delta
    # the decimal separator may not affect the result
    assert parse_iso8601_duration(duration_str.replace(",", ".")) == delta


@given(
    years=st.integers(min_value=-100, max_value=100),
    months=st.integers(min_value=-11, max_value=11),
    days=st.integers(min_value=-28, max_value=28),
    hours=st.integers(min_value=-23, max_value=23),
    minutes=st.integers(min_value=-59, max_value=59),
    seconds=st.integers(min_value=-59, max_value=59),
    microseconds=st.integers(min_value=-999999, max_value=999999),
)
def test_parse_values_fit_within_unit(
    years: int,
    months: int,
    days: int,
    hours: int,
    minutes: int,
    seconds: int,
    microseconds: int,
):
    total_seconds = seconds + microseconds / 1e6
    duration_str = f"P{years}Y{months}M{days}DT{hours}H{minutes}M{total_seconds:.6f}S"

    delta = parse_iso8601_duration(duration_str)

    assert delta.years == years
    assert delta.months == months
    assert delta.days == days
    assert delta.hours == hours
    assert delta.minutes == minutes
    # seconds and microseconds may have different signs in the input, so compare the
    # total rather than the individual components
    assert (
        delta.seconds * 1_000_000 + delta.microseconds
        == seconds * 1_000_000 + microseconds
    )


@given(
    years=st.integers(min_value=0, max_value=100),
    months=st.integers(min_value=0, max_value=11),
    days=st.integers(min_value=0, max_value=28),
    hours=st.integers(min_value=0, max_value=23),
    minutes=st.integers(min_value=0, max_value=59),
    seconds=st.integers(min_value=0, max_value=59),
    microseconds=st.integers(min_value=0, max_value=999999),
)
def test_parse_with_negative_duration_marker(
    years: int,
    months: int,
    days: int,
    hours: int,
    minutes: int,
    seconds: int,
    microseconds: int,
):
    total_seconds = seconds + microseconds / 1e6
    duration_str = f"-P{years}Y{months}M{days}DT{hours}H{minutes}M{total_seconds:.6f}S"

    delta = parse_iso8601_duration(duration_str)

    assert delta.years == -1 * years
    assert delta.months == -1 * months
    assert delta.days == -1 * days
    assert delta.hours == -1 * hours
    assert delta.minutes == -1 * minutes
    assert delta.seconds == -1 * seconds
    assert delta.microseconds == -1 * microseconds


@given(
    weeks=st.integers(min_value=-104, max_value=105),
    negative_prefix_in_front=...,
)
def test_week_durations(weeks: int, negative_prefix_in_front: bool):
    front_prefix = "-" if weeks < 0 and negative_prefix_in_front else ""
    weeks_val = abs(weeks) if weeks < 0 and negative_prefix_in_front else weeks
    duration_str = f"{front_prefix}P{weeks_val}W"

    delta = parse_iso8601_duration(duration_str)

    assert delta.weeks == weeks
    assert delta.days == 7 * weeks  # internal representation
    assert not delta.years
    assert not delta.months
    assert not delta.hours
    assert not delta.minutes
    assert not delta.seconds
    assert not delta.microseconds
    # test roundtrip
    assert parse_iso8601_duration(serialize_to_iso8601_duration(delta)) == delta


@given(weeks=st.floats(min_value=-5, max_value=5, allow_subnormal=False))
def test_parse_decimal_week_values(weeks: float):
    # limit resolution, this swallow values like -5e-100
    duration_str = f"P{weeks:.20f}W"

    delta = parse_iso8601_duration(duration_str)

    assert isinstance(delta, relativedelta)


@pytest.mark.parametrize(
    "duration_str",
    [
        "P",
        "PT",
        "P1DT",
        "P1H",
        "pt1h2m3s",
        "P1Y4W",
        "PW2D",
        "P(W",
        "P1D\n",
        "P)Y",
        "P&M",
        "P^D",
        "PToH",
        "PT+M",
        "PT-S",
        # no scientific notation supported
        "P0DT1e-06S",
        "P0DT1e06S",
        "P0DT1E06S",
        # ambiguous multiple minus signs
        "-P-3Y2M",
        "-P-3W",
        # only ASCII digits are allowed
        "P\u0663D",  # ARABIC-INDIC DIGIT THREE
        "PT\u0661H",  # ARABIC-INDIC DIGIT ONE
        "P1,\u0665D",  # ARABIC-INDIC DIGIT FIVE
        "P\u0663W",
        # Fractional years or months
        "P1.5Y",
        "P1.5M",
        # excessively long values
        f"P{'0' * 100}1D",
    ],
)
def test_it_raises_valueerror_for_invalid_durations(duration_str: str):
    with pytest.raises(ValueError):
        parse_iso8601_duration(duration_str)


@given(weeks=st.integers(min_value=-999, max_value=999))
def test_serialize_outputs_to_weeks_for_multiples_of_7(weeks: int):
    delta = relativedelta(days=7 * weeks)

    serialized = serialize_to_iso8601_duration(delta)

    if weeks != 0:
        expected = f"{'-' if weeks < 0 else ''}P{abs(weeks)}W"
        assert serialized == expected
    else:
        assert serialized == "P0D"


@given(
    years=st.integers(min_value=-100, max_value=100),
    months=st.integers(min_value=-11, max_value=11),
    days=st.integers(min_value=-28, max_value=28),
    hours=st.integers(min_value=-23, max_value=23),
    minutes=st.integers(min_value=-59, max_value=59),
    seconds=st.integers(min_value=-59, max_value=59),
    microseconds=st.integers(min_value=-999999, max_value=999999),
)
@example(years=1, months=0, days=14, hours=0, minutes=0, seconds=0, microseconds=0)
@example(years=0, months=1, days=14, hours=0, minutes=0, seconds=0, microseconds=0)
@example(years=0, months=0, days=14, hours=-3, minutes=0, seconds=0, microseconds=0)
@example(years=0, months=0, days=14, hours=0, minutes=5, seconds=0, microseconds=0)
@example(years=0, months=0, days=14, hours=0, minutes=0, seconds=17, microseconds=0)
@example(years=0, months=0, days=14, hours=0, minutes=0, seconds=0, microseconds=600)
def test_serialize_does_not_output_weeks_for_non_exact_multiples_of_7_days(
    years: int,
    months: int,
    days: int,
    hours: int,
    minutes: int,
    seconds: int,
    microseconds: int,
):
    assume(
        not (
            years == 0
            and months == 0
            and days % 7 == 0
            and hours == 0
            and minutes == 0
            and seconds == 0
            and microseconds == 0
        )
    )
    delta = relativedelta(
        years=years,
        months=months,
        days=days,
        hours=hours,
        minutes=minutes,
        seconds=seconds,
        microseconds=microseconds,
    )

    serialized = serialize_to_iso8601_duration(delta)
    assert "W" not in serialized


@given(
    years=st.integers(min_value=0, max_value=100),
    months=st.integers(min_value=0, max_value=11),
    days=st.integers(min_value=0, max_value=28),
    hours=st.integers(min_value=0, max_value=23),
    minutes=st.integers(min_value=0, max_value=59),
    seconds=st.integers(min_value=0, max_value=59),
    microseconds=st.integers(min_value=0, max_value=999999),
)
def test_serialize_normalizes_to_single_minus_prefix_for_all_negative_parts(
    years: int,
    months: int,
    days: int,
    hours: int,
    minutes: int,
    seconds: int,
    microseconds: int,
):
    delta = relativedelta(
        years=-years,
        months=-months,
        days=-days,
        hours=-hours,
        minutes=-minutes,
        seconds=-seconds,
        microseconds=-microseconds,
    )

    serialized = serialize_to_iso8601_duration(delta)

    if years == months == days == hours == minutes == seconds == microseconds == 0:
        assert serialized == "P0D"
    else:
        assert serialized.startswith("-")
        assert serialized.count("-") == 1
