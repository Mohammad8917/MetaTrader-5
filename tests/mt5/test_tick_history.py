from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

import pytest

from core.errors import DataValidationError, MT5OperationError, MT5UnavailableError
from mt5.market_data.tick_history import (
    TickCopyFlag,
    TickHistoryRequest,
    TickHistoryService,
)


START = datetime(2026, 1, 1, tzinfo=UTC)
END = START + timedelta(hours=1)


def tick(second: int) -> dict[str, int | float]:
    return {
        "time": second, "time_msc": second * 1000 + 123,
        "bid": 1.1, "ask": 1.2, "last": 1.15, "volume": 2,
    }


@pytest.mark.parametrize("flag", [TickCopyFlag.ALL, TickCopyFlag.INFO, TickCopyFlag.TRADE])
def test_from_dispatch_forwards_exact_arguments_and_flag(flag):
    client = Mock()
    client.call.return_value = [tick(2), tick(1)]
    request = TickHistoryRequest("EURUSD", "from", START, flag, count=50)

    result = TickHistoryService(client).fetch_ticks(request)

    assert client.call.call_args.args == ("copy_ticks_from", "EURUSD", START, 50, int(flag))
    assert len(result) == 2
    assert result[0].timestamp > result[1].timestamp
    assert result[0].timestamp.microsecond == 123000


def test_range_dispatch_and_utc_normalization():
    client = Mock()
    client.call.return_value = [tick(1)]
    local_start = datetime(2026, 1, 1, 2, tzinfo=__import__("datetime").timezone(timedelta(hours=2)))
    local_end = local_start + timedelta(hours=1)
    request = TickHistoryRequest("EURUSD", "range", local_start, TickCopyFlag.ALL, end=local_end)

    result = TickHistoryService(client).fetch_ticks(request)

    assert client.call.call_args.args == ("copy_ticks_range", "EURUSD", START, END, 0)
    assert len(result) == 1


@pytest.mark.parametrize(
    "kwargs",
    [
        {"symbol": "", "mode": "from", "start": START, "flags": 0, "count": 1},
        {"symbol": "EURUSD", "mode": "other", "start": START, "flags": 0, "count": 1},
        {"symbol": "EURUSD", "mode": "from", "start": datetime(2026, 1, 1), "flags": 0, "count": 1},
        {"symbol": "EURUSD", "mode": "from", "start": START, "flags": True, "count": 1},
        {"symbol": "EURUSD", "mode": "from", "start": START, "flags": 3, "count": 1},
        {"symbol": "EURUSD", "mode": "from", "start": START, "flags": 0, "count": 0},
        {"symbol": "EURUSD", "mode": "from", "start": START, "flags": 0, "count": True},
        {"symbol": "EURUSD", "mode": "from", "start": START, "flags": 0, "count": 1, "end": END},
        {"symbol": "EURUSD", "mode": "range", "start": START, "flags": 0, "end": START},
        {"symbol": "EURUSD", "mode": "range", "start": START, "flags": 0, "end": END, "count": 1},
        {"symbol": "EURUSD", "mode": "range", "start": START, "flags": 0},
    ],
)
def test_rejects_invalid_tick_requests(kwargs):
    with pytest.raises(ValueError):
        TickHistoryRequest(**kwargs)


def test_empty_and_short_results_are_returned_as_received():
    client = Mock()
    client.call.return_value = []
    request = TickHistoryRequest("EURUSD", "from", START, 0, count=500)
    assert TickHistoryService(client).fetch_ticks(request) == ()

    client.call.return_value = [tick(1), tick(2)]
    assert len(TickHistoryService(client).fetch_ticks(request)) == 2


@pytest.mark.parametrize(
    "error", [MT5UnavailableError("offline"), MT5OperationError("failed"), DataValidationError("bad")]
)
def test_errors_are_propagated(error):
    client = Mock()
    client.call.side_effect = error
    request = TickHistoryRequest("EURUSD", "from", START, 0, count=1)
    with pytest.raises(type(error)):
        TickHistoryService(client).fetch_ticks(request)


def test_malformed_tick_conversion_error_propagates():
    client = Mock()
    client.call.return_value = [{"time": 1}]
    request = TickHistoryRequest("EURUSD", "from", START, 0, count=1)
    with pytest.raises(DataValidationError):
        TickHistoryService(client).fetch_ticks(request)


def test_service_rejects_invalid_client_and_request():
    with pytest.raises(TypeError):
        TickHistoryService(object())  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        TickHistoryService(Mock()).fetch_ticks(object())  # type: ignore[arg-type]
