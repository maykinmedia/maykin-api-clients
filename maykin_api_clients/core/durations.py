"""
ISO-8601 duration parser and serializer.

This is cobbled together from various open source packages that don't appear to be
maintained any longer and/or have known issues, such as:

* https://github.com/CodeYellowBV/django-relativedelta/blob/a62261c287eb49fe88da96bed87668ec82047ee6/src/relativedeltafield/utils.py
* https://github.com/gweis/isodate/blob/17cb25eb7bc3556a68f3f7b241313e9bb8b23760/src/isodate/isoduration.py

The specification is taken from Wikipedia: https://en.wikipedia.org/wiki/ISO_8601#Durations

Notable deviations from the standard:

* negative values are accepted for individual components rather than only accepting a
  negative prefix for the whole duration
* the "agreed between parties" formats ``PYYYYMMDDThhmmss`` and
  ``P[YYYY]-[MM]-[DD]T[hh]:[mm]:[ss]`` are not supported.
* fractional years and months (e.g. ``P0.5Y``) are not supported, as relativedelta
  cannot express them. A :class:`ValueError` is raised instead.

This favours compatibility with known systems that use django-relativedelta.
"""

import re
from decimal import Decimal
from typing import Final

from dateutil.relativedelta import relativedelta

ISO_8601_DURATION_PARTS: Final[tuple[str, ...]] = ("Y", "M", "D", "T", "H", "M", "S")
KWARGS: Final[tuple[str, ...]] = (
    "years",
    "months",
    "days",
    "",
    "hours",
    "minutes",
    "seconds",
)

# int or floats, either ``.`` or ``,`` as decimal separator. Note that ``\d`` is not
# used, as it matches any unicode digit rather than only ASCII digits.
RE_NUMERIC = r"-?[0-9]+(?:(\.|,)[0-9]+)?"
ZERO: Final = Decimal(0)
ISO_8601_DURATION_RE = re.compile(
    r"^-?P"
    rf"(?:(?P<years>{RE_NUMERIC})Y)?"
    rf"(?:(?P<months>{RE_NUMERIC})M)?"
    # weeks are deliberately absent - they cannot be mixed with other parts
    rf"(?:(?P<days>{RE_NUMERIC})D)?"
    rf"(?:T"
    rf"(?:(?P<hours>{RE_NUMERIC})H)?"
    rf"(?:(?P<minutes>{RE_NUMERIC})M)?"
    rf"(?:(?P<seconds>{RE_NUMERIC})S)?"
    r")?"
    r"\Z"
)


def parse_iso8601_duration(duration: str) -> relativedelta:
    """
    Parse an ISO-8601 duration string into a relative delta.

    There are quite some dialects for the ISO-8601 durations, in particular handling
    negative values. We're deliberate a bit tolerant in what we accept, as long as we
    can express it in a relativedelta.
    """
    if not duration.startswith(("P", "-P")) or not duration.endswith(
        ISO_8601_DURATION_PARTS + ("W",)
    ):
        raise ValueError("Invalid ISO-8601 duration string.")

    # 6 parts, each with 7 chars -> 42 + 8 fixed chars + some wriggle room
    if len(duration) > 70:
        raise ValueError("Suspicious input detected, refusing to process it.")

    is_negative = duration[0] == "-"
    # A leading minus combined with signed components (e.g. "-P1DT-1H") is ambiguous,
    # so we reject it. Without a leading minus, signed components are allowed. Negative
    # values are part of the ISO 8601-2 extension.
    if is_negative and duration.count("-") > 1:
        raise ValueError("Invalid ISO-8601 duration string.")

    # week-based durations are very strict - only PnW as format is allowed.
    if "W" in duration:
        if not duration.endswith("W"):
            raise ValueError("Invalid ISO-8601 duration string (expected 'PnW').")
        start = 2 if is_negative else 1
        if not re.fullmatch(RE_NUMERIC, raw_weeks := duration[start:-1]):
            raise ValueError("Invalid ISO-8601 duration string.")
        num_weeks = _to_decimal(raw_weeks)
        if is_negative:
            num_weeks *= -1
        return _to_relativedelta(days=num_weeks * 7)

    match = ISO_8601_DURATION_RE.match(duration)
    if match is None or duration.endswith("T"):
        raise ValueError("Invalid ISO-8601 duration string.")

    values: dict[str, Decimal] = {}
    for key, value in match.groupdict().items():
        if value is None:
            continue
        parsed_value = _to_decimal(value)
        if is_negative:
            # Guaranteed by the double sign check earlier
            assert parsed_value >= 0
            parsed_value *= -1
        values[key] = parsed_value

    return _to_relativedelta(
        years=values.get("years", ZERO),
        months=values.get("months", ZERO),
        days=values.get("days", ZERO),
        hours=values.get("hours", ZERO),
        minutes=values.get("minutes", ZERO),
        seconds=values.get("seconds", ZERO),
    )


def _to_decimal(value: str) -> Decimal:
    return Decimal(value.replace(",", "."))


def _to_relativedelta(
    *,
    years: Decimal = ZERO,
    months: Decimal = ZERO,
    days: Decimal = ZERO,
    hours: Decimal = ZERO,
    minutes: Decimal = ZERO,
    seconds: Decimal = ZERO,
) -> relativedelta:
    """
    Build a relativedelta with integer components only.

    relativedelta happily stores floats, but its internal normalization (carrying
    overflow with ``divmod``) then introduces float noise. Instead, the exact decimal
    values are used and any fractional part is pushed down into the next smaller unit,
    ending with the microseconds (rounded half-even). The sign of each component is
    preserved, so ``P1DT-1H`` stays as written rather than becoming ``PT23H``.
    """
    # relativedelta rejects fractional years/months due to ambiguity
    if years != int(years) or months != int(months):
        raise ValueError("Fractional years or months are not supported.")

    whole_days = int(days)
    hours += (days - whole_days) * 24
    whole_hours = int(hours)
    minutes += (hours - whole_hours) * 60
    whole_minutes = int(minutes)
    seconds += (minutes - whole_minutes) * 60
    microseconds = int((seconds * 1_000_000).to_integral_value())

    return relativedelta(
        years=int(years),
        months=int(months),
        days=whole_days,
        hours=whole_hours,
        minutes=whole_minutes,
        microseconds=microseconds,
    )


def serialize_to_iso8601_duration(duration: relativedelta) -> str:
    """
    Serialize a relative delta into an ISO-8601 duration string.

    Known limitations:

    * Only the relative components (years, months, days, hours, minutes, seconds and
      microseconds) are serialized. The ``leapdays`` field is ignored - it cannot be
      expressed in ISO-8601. The absolute fields are irrelevant for our durations.
    * Components holding floats are output as-is, which can produce a fraction on a
      component that is not the smallest one present, e.g.
      ``relativedelta(hours=1.5, minutes=3)`` becomes ``PT1.5H3M``. The standard only
      allows a fraction on the smallest component. Relative deltas produced by
      :func:`parse_iso8601_duration` only contain integers and are not affected.
    """
    # treat the PnW format as exception - note that relativedelta internally converts
    # weeks into ``7 days * num weeks``
    as_weeks = (
        (num_weeks := duration.weeks) != 0
        and (num_weeks == (duration.days / 7))
        and not duration.years
        and not duration.months
        and not duration.hours
        and not duration.minutes
        and not duration.seconds
        and not duration.microseconds
    )

    if as_weeks:
        prefix = ""
        if num_weeks < 0:
            prefix = "-"
            num_weeks *= -1
        return f"{prefix}P{num_weeks}W"

    if not bool(duration):
        return "P0D"

    all_negative = all(
        [
            duration.years <= 0,
            duration.months <= 0,
            duration.days <= 0,
            duration.hours <= 0,
            duration.minutes <= 0,
            duration.seconds <= 0,
            duration.microseconds <= 0,
        ]
    )

    date_parts: list[str] = []
    if years := duration.years:
        if years <= 0 and all_negative:
            years *= -1
        date_parts.append(f"{_format_number(years)}Y")

    if months := duration.months:
        if months <= 0 and all_negative:
            months *= -1
        date_parts.append(f"{_format_number(months)}M")

    if days := duration.days:
        if days <= 0 and all_negative:
            days *= -1
        date_parts.append(f"{_format_number(days)}D")

    time_parts: list[str] = []
    if hours := duration.hours:
        if hours <= 0 and all_negative:
            hours *= -1
        time_parts.append(f"{_format_number(hours)}H")

    if minutes := duration.minutes:
        if minutes <= 0 and all_negative:
            minutes *= -1
        time_parts.append(f"{_format_number(minutes)}M")

    seconds, microseconds = duration.seconds, duration.microseconds
    if seconds or microseconds:
        if seconds <= 0 and all_negative:
            seconds *= -1
        if microseconds <= 0 and all_negative:
            microseconds *= -1
        total_seconds = _as_decimal(seconds) + _as_decimal(microseconds) / 1_000_000
        time_parts.append(f"{_format_number(total_seconds)}S")

    parts = date_parts
    if time_parts:
        parts += ["T", *time_parts]

    return f"{'-' if all_negative else ''}P{''.join(parts)}"


def _as_decimal(value: float | Decimal) -> Decimal:
    # repr gives the shortest representation that round-trips, avoiding the binary
    # noise that ``Decimal(0.1)`` would expose
    return value if isinstance(value, Decimal) else Decimal(repr(value))


def _format_number(value: float | Decimal) -> str:
    """
    Format a number without scientific notation and without redundant trailing zeros.
    """
    return f"{_as_decimal(value).normalize():f}"
