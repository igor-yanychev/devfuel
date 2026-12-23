"""Datetime helpers – all datetimes stored as naive UTC."""

from datetime import datetime, timezone


def utc_now() -> datetime:
    """Return the current UTC time as a naive (tzinfo-free) datetime."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def to_naive_utc(dt: datetime) -> datetime:
    """Convert an aware datetime to naive UTC; pass-through if already naive."""
    if dt.tzinfo is None:
        return dt
    return dt.astimezone(timezone.utc).replace(tzinfo=None)
