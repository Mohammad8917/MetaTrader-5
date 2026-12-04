"""Conversion of MT5 tick records into canonical ticks.

Responsibility: map MT5 tick records to internal Tick objects only.
Version: v1.00
Python: 3.13.17+
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from core.contracts import Tick
from mt5.market_data.timeutil import from_epoch_seconds


def tick_from_mt5(record: Any) -> Tick:
    def value(key: str, default: Any = 0) -> Any:
        return record[key] if isinstance(record, Mapping) else getattr(record, key, default)

    timestamp = value("time")
    if timestamp is None:
        raise ValueError("MT5 tick record is missing 'time'")
    return Tick(
        timestamp=from_epoch_seconds(float(timestamp)),
        bid=float(value("bid")),
        ask=float(value("ask")),
        last=float(value("last")),
        volume=float(value("volume", value("volume_real", 0.0))),
    )


def ticks_from_mt5(records: Iterable[Any]) -> tuple[Tick, ...]:
    return tuple(tick_from_mt5(record) for record in records)
