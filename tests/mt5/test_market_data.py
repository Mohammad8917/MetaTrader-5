from datetime import UTC, datetime
from math import isclose
from types import SimpleNamespace

import pytest

from core.contracts import Candle, Tick
from core.errors import DataValidationError
from mt5.market_data.adaptive_lookback import AdaptiveLookback
from mt5.market_data.candles import candle_from_mt5, candles_from_mt5
from mt5.market_data.ticks import tick_from_mt5, ticks_from_mt5
from mt5.market_data.timeframes import Timeframe, normalize_timeframe
from mt5.market_data.timeutil import from_epoch_seconds, to_utc
from mt5.market_data.validator import validate_candles


def test_timeframe_normalization_accepts_enum_case_and_whitespace() -> None:
    assert normalize_timeframe(" h4 ") is Timeframe.H4
    assert normalize_timeframe(Timeframe.M15) is Timeframe.M15


@pytest.mark.parametrize("value", ["", "H99", "h4x", None, 4])
def test_timeframe_normalization_rejects_unknown_values(value: object) -> None:
    with pytest.raises(ValueError):
        normalize_timeframe(value)  # type: ignore[arg-type]


def test_epoch_and_datetime_conversion_to_utc() -> None:
    value = from_epoch_seconds(1_700_000_000)
    assert value == datetime(2023, 11, 14, 22, 13, 20, tzinfo=UTC)
    assert to_utc(value) is value
    with pytest.raises(ValueError, match="Naive"):
        to_utc(datetime(2026, 1, 1))
    with pytest.raises(ValueError, match="datetime"):
        to_utc("2026-01-01")  # type: ignore[arg-type]


@pytest.mark.parametrize("value", [True, float("nan"), float("inf"), "123", 10**100])
def test_epoch_conversion_rejects_invalid_or_out_of_range_values(value: object) -> None:
    with pytest.raises(ValueError):
        from_epoch_seconds(value)  # type: ignore[arg-type]


def test_candle_conversion_supports_mapping_and_attribute_records() -> None:
    mapping = {
        "time": 1_700_000_000, "open": 1.0, "high": 2.0, "low": 0.5,
        "close": 1.5, "tick_volume": 10, "spread": 2, "real_volume": 4,
    }
    candle = candle_from_mt5(mapping)
    assert isinstance(candle, Candle)
    assert candle.tick_volume == 10
    record = SimpleNamespace(
        time=1_700_000_001, open=1.0, high=2.0, low=0.5, close=1.5,
        tick_volume=3, spread=1, real_volume=0,
    )
    assert candle_from_mt5(record).timestamp.timestamp() == 1_700_000_001
    assert len(candles_from_mt5([mapping, record])) == 2


def test_candle_conversion_rejects_missing_and_invalid_fields() -> None:
    with pytest.raises(DataValidationError, match="missing"):
        candle_from_mt5({"open": 1})
    invalid = {"time": 1, "open": 1, "high": 0, "low": 0, "close": 1}
    with pytest.raises(DataValidationError):
        candle_from_mt5(invalid)
    invalid_volume = {
        "time": 1, "open": 1, "high": 2, "low": 0, "close": 1, "tick_volume": 1.5
    }
    with pytest.raises(DataValidationError, match="integer"):
        candle_from_mt5(invalid_volume)
    with pytest.raises(DataValidationError, match="iterable"):
        candles_from_mt5(None)  # type: ignore[arg-type]


def test_tick_conversion_prefers_millisecond_timestamp_and_real_volume() -> None:
    tick = tick_from_mt5({
        "time": 1_700_000_000,
        "time_msc": 1_700_000_000_123,
        "bid": 1.1, "ask": 1.2, "last": 1.15,
        "volume": 2, "volume_real": 2.75,
    })
    assert isinstance(tick, Tick)
    assert tick.timestamp.microsecond == 123000
    assert isclose(tick.volume, 2.75)
    second_tick = tick_from_mt5({
        "time": 1_700_000_000, "bid": 1, "ask": 2, "volume": 3
    })
    assert second_tick.volume == 3
    assert len(ticks_from_mt5([{"time": 1, "bid": 1, "ask": 2}])) == 1
    attribute_tick = SimpleNamespace(
        time=1_700_000_000, bid=1.1, ask=1.2, last=1.15, volume=1.0
    )
    assert tick_from_mt5(attribute_tick).bid == 1.1


def test_tick_conversion_rejects_missing_or_invalid_fields() -> None:
    with pytest.raises(DataValidationError, match="missing"):
        tick_from_mt5({"time": 1})
    with pytest.raises(DataValidationError):
        tick_from_mt5({"time": 1, "bid": 2, "ask": 1})
    with pytest.raises(DataValidationError, match="iterable"):
        ticks_from_mt5(None)  # type: ignore[arg-type]


def _candle(second: int) -> Candle:
    return Candle(datetime.fromtimestamp(second, UTC), 1, 2, 0, 1)


def test_candle_validator_checks_type_empty_and_ordering() -> None:
    candles = [_candle(1), _candle(2)]
    validate_candles(candles)
    validate_candles([_candle(2), _candle(1)], require_chronological=False)
    for values in ([], "not candles", [candles[0], object()]):
        with pytest.raises(DataValidationError):
            validate_candles(values)  # type: ignore[arg-type]
    with pytest.raises(DataValidationError, match="strictly increasing"):
        validate_candles([_candle(1), _candle(1)])
    with pytest.raises(DataValidationError, match="boolean"):
        validate_candles(candles, require_chronological=1)  # type: ignore[arg-type]


def test_adaptive_lookback_normal_and_insufficient_paths() -> None:
    policy = AdaptiveLookback(minimum_bars=100, maximum_bars=500, growth_factor=2)
    assert policy.next_size(0, data_insufficient=True) == 100
    assert policy.next_size(100, data_insufficient=True) == 200
    assert policy.next_size(400, data_insufficient=True) == 500
    assert policy.next_size(50, data_insufficient=False) == 100
    assert policy.next_size(900, data_insufficient=False) == 500
    assert policy.next_size(10**1000, data_insufficient=True) == 500


@pytest.mark.parametrize(
    "kwargs",
    [
        {"minimum_bars": 0},
        {"minimum_bars": 10, "maximum_bars": 9},
        {"minimum_bars": True},
        {"growth_factor": 1},
        {"growth_factor": float("nan")},
    ],
)
def test_adaptive_lookback_rejects_invalid_configuration(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        AdaptiveLookback(**kwargs)  # type: ignore[arg-type]


def test_adaptive_lookback_rejects_invalid_runtime_arguments() -> None:
    policy = AdaptiveLookback()
    for current in (-1, True, 1.5):
        with pytest.raises(ValueError):
            policy.next_size(current, data_insufficient=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="boolean"):
        policy.next_size(100, data_insufficient=1)  # type: ignore[arg-type]
