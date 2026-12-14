"""Time semantics from the data contract (Q-S1, A4).

- Event times are timezone-aware instants normalized to UTC. A timestamp with
  no offset is ambiguous and rejected.
- Each branch has one IANA time zone. Business dates are derived from an
  instant and the branch zone; they are never supplied.
- A week is Monday to Sunday of branch-local business dates.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class AmbiguousTimestamp(ValueError):
    """A timestamp with no offset or zone (contract: rejected as ambiguous)."""


class InvalidTimestamp(ValueError):
    """A value that is not a parseable ISO 8601 timestamp or date."""


@lru_cache(maxsize=None)
def zone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError) as exc:
        raise InvalidTimestamp(f"unknown IANA time zone {name!r}") from exc


def parse_instant(value: object) -> datetime:
    """Parse an ISO 8601 instant with an explicit offset and normalize to UTC."""
    if not isinstance(value, str):
        raise InvalidTimestamp(f"timestamp must be a string, got {type(value).__name__}")
    text = value.strip()
    if text[-1:] in ("Z", "z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise InvalidTimestamp(f"not an ISO 8601 timestamp: {value!r}") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise AmbiguousTimestamp(f"timestamp has no offset or zone: {value!r}")
    return parsed.astimezone(timezone.utc)


def parse_date(value: object) -> date:
    if not isinstance(value, str):
        raise InvalidTimestamp(f"date must be a string, got {type(value).__name__}")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise InvalidTimestamp(f"not an ISO 8601 date: {value!r}") from exc


def format_instant(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def business_date(instant_utc: datetime, zone_name: str) -> date:
    """The branch-local calendar date of an instant."""
    return instant_utc.astimezone(zone(zone_name)).date()


def week_start(day: date) -> date:
    """Monday of the Monday-to-Sunday week containing ``day``."""
    return day - timedelta(days=day.weekday())


def week_end(start: date) -> date:
    return start + timedelta(days=6)


def complete_weeks(start: date, through: date) -> tuple[date, int]:
    """``(first_monday, count)`` of Monday-to-Sunday weeks lying entirely inside
    ``[start, through]`` (Q-S9)."""
    first_monday = start + timedelta(days=(-start.weekday()) % 7)
    return first_monday, max(0, ((through - first_monday).days + 1) // 7)


def local_midnight_utc(day: date, zone_name: str) -> datetime:
    """The instant at which ``day`` begins in the given zone, in UTC."""
    return datetime.combine(day, time(0, 0), tzinfo=zone(zone_name)).astimezone(timezone.utc)
