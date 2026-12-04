"""Timestamp normalization utilities for broker data.

Responsibility: convert epoch timestamps and datetimes to timezone-aware UTC.
Version: v1.00
Python: 3.13.17+
"""
from datetime import datetime, timezone


def from_epoch_seconds(value: int | float) -> datetime:
    return datetime.fromtimestamp(value, tz=timezone.utc)


def to_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        raise ValueError("Naive datetime is not accepted")
    return value.astimezone(timezone.utc)
