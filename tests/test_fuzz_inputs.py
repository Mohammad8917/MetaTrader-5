"""Deterministic adversarial-input tests without external fuzzing dependencies.

Responsibility: probe conversion boundaries with reproducible generated inputs.
Version: v1.00
Python: 3.13.17+
"""
import random

import pytest

from core.errors import DataValidationError
from mt5.market_data.candles import candle_from_mt5
from mt5.market_data.ticks import tick_from_mt5


@pytest.mark.parametrize("seed", [0, 1, 7, 42, 20261204])
def test_generated_valid_candle_records_round_trip_invariants(seed: int) -> None:
    generator = random.Random(seed)
    for index in range(500):
        low = generator.uniform(0.00001, 100.0)
        high = low + generator.uniform(0.00001, 10.0)
        opening = generator.uniform(low, high)
        closing = generator.uniform(low, high)
        record = {
            "time": 1_700_000_000 + index,
            "open": opening,
            "high": high,
            "low": low,
            "close": closing,
            "tick_volume": generator.randrange(0, 2**31),
            "spread": generator.randrange(0, 100_000),
            "real_volume": generator.randrange(0, 2**63),
        }
        candle = candle_from_mt5(record)
        assert candle.low <= min(candle.open, candle.close)
        assert candle.high >= max(candle.open, candle.close)


@pytest.mark.parametrize(
    "field,value",
    [
        ("open", True),
        ("high", False),
        ("low", True),
        ("close", False),
    ],
)
def test_candle_conversion_rejects_boolean_prices(field: str, value: bool) -> None:
    record = {
        "time": 1_700_000_000,
        "open": 1.0,
        "high": 2.0,
        "low": 0.5,
        "close": 1.5,
    }
    record[field] = value
    with pytest.raises(DataValidationError):
        candle_from_mt5(record)


@pytest.mark.parametrize("field", ["bid", "ask", "last", "volume"])
def test_tick_conversion_rejects_boolean_numeric_fields(field: str) -> None:
    record = {
        "time": 1_700_000_000,
        "bid": 1.0,
        "ask": 1.2,
        "last": 1.1,
        "volume": 1.0,
    }
    record[field] = True
    with pytest.raises(DataValidationError):
        tick_from_mt5(record)


@pytest.mark.parametrize("value", [True, False])
def test_tick_conversion_rejects_boolean_timestamp(value: bool) -> None:
    with pytest.raises(DataValidationError):
        tick_from_mt5(
            {"time": value, "bid": 1.0, "ask": 1.2}
        )

@pytest.mark.parametrize("value", [True, "not-a-number"])
def test_tick_conversion_rejects_invalid_millisecond_timestamp(value: object) -> None:
    with pytest.raises(DataValidationError):
        tick_from_mt5(
            {
                "time": 1_700_000_000,
                "time_msc": value,
                "bid": 1.0,
                "ask": 1.2,
            }
        )
