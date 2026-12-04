from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

import pytest

from core.errors import DataValidationError, MT5OperationError, MT5UnavailableError
from mt5.market_data.history import CandleHistoryRequest, HistoryService
from mt5.market_data.timeframes import Timeframe
from mt5.market_data.validator import validate_candles as real_validate_candles


START = datetime(2026, 1, 1, tzinfo=UTC)
END = START + timedelta(days=1)


def rate(second: int = 1) -> dict[str, int | float]:
    return {
        "time": second, "open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5,
        "tick_volume": 10, "spread": 2, "real_volume": 4,
    }


@pytest.mark.parametrize(
    ("mode", "kwargs", "operation", "expected_tail", "timeframe"),
    [
        ("from", {"start": START, "count": 20}, "copy_rates_from", (START, 20), 16_388),
        ("from_pos", {"start_pos": 3, "count": 20}, "copy_rates_from_pos", (3, 20), 16_388),
        ("range", {"start": START, "end": END}, "copy_rates_range", (START, END), 16_388),
    ],
)
def test_dispatches_exact_rates_operation(mode, kwargs, operation, expected_tail, timeframe):
    client = Mock()
    client.call.return_value = [rate()]
    request = CandleHistoryRequest("EURUSD", "h4", mode, **kwargs)
    result = HistoryService(client).fetch_candles(request)
    assert len(result) == 1
    assert client.call.call_args.args[0] == operation
    assert client.call.call_args.args[1] == "EURUSD"
    assert client.call.call_args.args[2] == timeframe
    assert client.call.call_args.args[3:] == expected_tail


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (Timeframe.M1, 1), (Timeframe.M2, 2), (Timeframe.M3, 3), (Timeframe.M4, 4),
        (Timeframe.M5, 5), (Timeframe.M6, 6), (Timeframe.M10, 10), (Timeframe.M12, 12),
        (Timeframe.M15, 15), (Timeframe.M20, 20), (Timeframe.M30, 30),
        (Timeframe.H1, 16385), (Timeframe.H2, 16386), (Timeframe.H3, 16387),
        (Timeframe.H4, 16388), (Timeframe.H6, 16390), (Timeframe.H8, 16392),
        (Timeframe.H12, 16396), (Timeframe.D1, 16408), (Timeframe.W1, 32769),
        (Timeframe.MN1, 49153),
    ],
)
def test_all_timeframes_translate_to_official_mt5_identifiers(value, expected):
    client = Mock()
    client.call.return_value = []
    request = CandleHistoryRequest("EURUSD", value, "from", start=START, count=1)
    HistoryService(client).fetch_candles(request)
    assert client.call.call_args.args[2] == expected


@pytest.mark.parametrize(
    "kwargs",
    [
        {"symbol": "", "timeframe": "H1", "mode": "from", "start": START, "count": 1},
        {"symbol": "EURUSD", "timeframe": "H99", "mode": "from", "start": START, "count": 1},
        {"symbol": "EURUSD", "timeframe": "H1", "mode": "unknown", "start": START, "count": 1},
        {"symbol": "EURUSD", "timeframe": "H1", "mode": "from", "start": START, "count": 0},
        {"symbol": "EURUSD", "timeframe": "H1", "mode": "from", "start": START, "count": True},
        {"symbol": "EURUSD", "timeframe": "H1", "mode": "from", "start": datetime(2026, 1, 1), "count": 1},
        {"symbol": "EURUSD", "timeframe": "H1", "mode": "from", "count": 1},
        {"symbol": "EURUSD", "timeframe": "H1", "mode": "from", "start": START, "count": 1, "end": END},
        {"symbol": "EURUSD", "timeframe": "H1", "mode": "from_pos", "start_pos": -1, "count": 1},
        {"symbol": "EURUSD", "timeframe": "H1", "mode": "from_pos", "start_pos": True, "count": 1},
        {"symbol": "EURUSD", "timeframe": "H1", "mode": "from_pos", "start_pos": 0, "count": 1, "start": START},
        {"symbol": "EURUSD", "timeframe": "H1", "mode": "range", "start": START, "end": START},
        {"symbol": "EURUSD", "timeframe": "H1", "mode": "range", "start": END, "end": START},
        {"symbol": "EURUSD", "timeframe": "H1", "mode": "range", "start": START, "end": datetime(2026, 1, 2)},
        {"symbol": "EURUSD", "timeframe": "H1", "mode": "range", "start": START, "end": END, "count": 1},
    ],
)
def test_rejects_invalid_requests(kwargs):
    with pytest.raises(ValueError):
        CandleHistoryRequest(**kwargs)


def test_empty_and_short_results_are_returned_without_synthesis(monkeypatch):
    client = Mock()
    client.call.return_value = []
    request = CandleHistoryRequest("EURUSD", "M1", "from", start=START, count=100)
    validator = Mock(wraps=real_validate_candles)
    monkeypatch.setattr("mt5.market_data.history.validate_candles", validator)

    assert HistoryService(client).fetch_candles(request) == ()
    validator.assert_not_called()

    client.call.return_value = [rate(1), rate(2)]
    result = HistoryService(client).fetch_candles(request)
    assert len(result) == 2
    validator.assert_called_once()


def test_conversion_and_chronological_validation_errors_propagate():
    client = Mock()
    request = CandleHistoryRequest("EURUSD", "M1", "from", start=START, count=2)
    client.call.return_value = [{"bad": "record"}]
    with pytest.raises(DataValidationError):
        HistoryService(client).fetch_candles(request)
    client.call.return_value = [rate(2), rate(1)]
    with pytest.raises(DataValidationError, match="strictly increasing"):
        HistoryService(client).fetch_candles(request)


@pytest.mark.parametrize("error", [MT5UnavailableError("offline"), MT5OperationError("failed")])
def test_mt5_errors_are_not_swallowed(error):
    client = Mock()
    client.call.side_effect = error
    request = CandleHistoryRequest("EURUSD", "M1", "from", start=START, count=1)
    with pytest.raises(type(error)):
        HistoryService(client).fetch_candles(request)


def test_service_rejects_invalid_client_and_request():
    with pytest.raises(TypeError):
        HistoryService(object())  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        HistoryService(Mock()).fetch_candles(object())  # type: ignore[arg-type]
