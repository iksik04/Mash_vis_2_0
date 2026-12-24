"""UTC date-time helpers for domain models."""

from datetime import UTC, datetime


def utc_now() -> datetime:
    """Return the current date and time as a timezone-aware UTC value."""
    return datetime.now(UTC)


def as_utc(value: datetime) -> datetime:
    """Normalize an aware date-time to UTC; reject naive values."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("A timezone-aware datetime is required.")
    return value.astimezone(UTC)