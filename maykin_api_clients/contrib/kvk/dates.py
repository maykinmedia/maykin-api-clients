"""
Opt-in parsing of KvK dates into Python types.

The KvK APIs send dates as ``yyyymmdd`` strings, where an unknown month and/or day is
sent as ``00`` (e.g. ``"20120100"``). The structs keep these as plain strings (see
:data:`~maykin_api_clients.contrib.kvk.common.KvKDate`); :class:`PartialDate` turns
them into something usable without guessing the unknown parts.
"""

import calendar
import re
from dataclasses import dataclass
from datetime import date
from typing import Self

from maykin_api_clients.core import UNSET, UnsetType

_KVK_DATE_RE = re.compile(r"[0-9]{8}")


@dataclass(frozen=True, slots=True)
class PartialDate:
    """
    A date of which the month and/or day may be unknown.

    Deliberately not orderable - whether ``2012-01-??`` comes before ``2012-01-15`` is
    ambiguous. Compare :meth:`earliest` or :meth:`latest` instead, whichever fits the
    use case.

    .. note:: the year is required - KvK doesn't document unknown years.
    """

    year: int
    month: int | None = None
    day: int | None = None

    def __post_init__(self) -> None:
        if self.month is None and self.day is not None:
            raise ValueError("A day requires a month.")
        # validates the year, month and day ranges
        self.earliest()

    @classmethod
    def parse(cls, value: str) -> Self:
        """
        Parse a KvK ``yyyymmdd`` date, with ``00`` for the unknown parts.

        :raises ValueError: if the value is not a valid (partial) KvK date.
        """
        if not _KVK_DATE_RE.fullmatch(value):
            raise ValueError(f"Expected a 'yyyymmdd' date, got {value!r}.")
        year, month, day = int(value[:4]), int(value[4:6]), int(value[6:])
        return cls(year=year, month=month or None, day=day or None)

    @property
    def is_complete(self) -> bool:
        return self.month is not None and self.day is not None

    def as_date(self) -> date | None:
        """
        The :class:`datetime.date`, or ``None`` if the date is incomplete.
        """
        return self.earliest() if self.is_complete else None

    def earliest(self) -> date:
        """
        The earliest date this partial date can be, e.g. 2012-01-01 for 2012-01-??.
        """
        return date(self.year, self.month or 1, self.day or 1)

    def latest(self) -> date:
        """
        The latest date this partial date can be, e.g. 2012-01-31 for 2012-01-??.
        """
        month = self.month or 12
        day = self.day or calendar.monthrange(self.year, month)[1]
        return date(self.year, month, day)

    def __str__(self) -> str:
        """
        Format as KvK date, the inverse of :meth:`parse`.
        """
        return f"{self.year:04d}{self.month or 0:02d}{self.day or 0:02d}"


def parse_optional(value: str | UnsetType) -> PartialDate | None:
    """
    Parse a KvK date if there is one - for struct properties on optional fields.
    """
    return None if value is UNSET else PartialDate.parse(value)
