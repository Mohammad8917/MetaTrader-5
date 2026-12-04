"""Deterministic high-volume tests for conversion and validation hot paths.

Responsibility: exercise bounded in-memory stress scenarios for phase-01 contracts.
Version: v1.00
Python: 3.13.17+
"""
from datetime import UTC, datetime, timedelta

import pytest

from core.contracts import Candle
from core.errors import DataValidationError
from mt5.market_data.candles import candles_from_mt5
from mt5.market_data.ticks import ticks_from_mt5
from mt5.market_data.validator import validate_candles


def test_large_candle_batch_preserves_count_order_and_values() -> None:
    count = 20_000
    start = 1_700_000_000
    records = [
        {
            "time": start + index,
            "open": 1.0,
            "high": 1.2,
            "low": 0.8,
            "close": 1.1,
            "tick_volume": index,
            "spread": 2,
            "real_volume": index * 2,
        }
        for index in range(count)
    ]

    candles = candles_from_mt5(records)
    validate_candles(candles)

    assert len(candles) == count
    assert candles[0].timestamp.timestamp() == start
    assert candles[-1].timestamp.timestamp() == start + count - 1
    assert candles[-1].real_volume == (count - 1) * 2


def test_large_tick_batch_preserves_millisecond_precision_and_count() -> None:
    count = 20_000
    start_ms = 1_700_000_000_000
    records = [
        {
            "time": start_ms // 1000,
            "time_msc": start_ms + index,
            "bid": 1.1,
            "ask": 1.2,
            "last": 1.15,
            "volume": 1,
        }
        for index in range(count)
    ]

    ticks = ticks_from_mt5(records)

    assert len(ticks) == count
    assert ticks[0].timestamp.microsecond == 0
    assert ticks[1].timestamp.microsecond == 1_000
    assert ticks[-1].timestamp.microsecond == (count - 1) * 1_000 % 1_000_000


def test_validator_handles_large_valid_sequence_and_rejects_last_duplicate() -> None:
    start = datetime(2026, 1, 1, tzinfo=UTC)
    candles = [
        Candle(start + timedelta(seconds=index), 1.0, 1.2, 0.8, 1.1)
        for index in range(20_000)
    ]
    validate_candles(candles)
    candles[-1] = candles[-2]
    with pytest.raises(DataValidationError, match="strictly increasing"):
        validate_candles(candles)
