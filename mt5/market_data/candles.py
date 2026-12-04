"""Conversion of MT5 rate records into canonical candles.

Responsibility: map MT5 OHLCV records; validation is delegated to contracts/validator.
Version: v1.00
Python: 3.13.17+
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from core.contracts import Candle
from mt5.market_data.timeutil import from_epoch_seconds


def candle_from_mt5(record: Any) -> Candle:
    def value(key: str, default: Any = None) -> Any:
        return record[key] if isinstance(record, Mapping) else getattr(record, key, default)

    timestamp = value("time")
    if timestamp is None:
        raise ValueError("MT5 candle record is missing 'time'")
    return Candle(
        timestamp=from_epoch_seconds(float(timestamp)),
        open=float(value("open")),
        high=float(value("high")),
        low=float(value("low")),
        close=float(value("close")),
        tick_volume=int(value("tick_volume", 0)),
        spread=int(value("spread", 0)),
        real_volume=int(value("real_volume", 0)),
    )


def candles_from_mt5(records: Iterable[Any]) -> tuple[Candle, ...]:
    return tuple(candle_from_mt5(record) for record in records)
