from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone, tzinfo
from decimal import Decimal
from typing import cast

import pytest

from metatrader.adapters.metatrader.market_data import (
    MetaTrader5MarketDataError,
    MetaTrader5MarketDataObservationAdapter,
    _identify_current_bar,
    _materialize_rows,
    _read_row_field,
)
from metatrader.adapters.metatrader.session import MetaTrader5SessionOwner
from metatrader.domain.market_data.rates import (
    BarCompletion,
    CompletionEvidence,
    HistoryCoverage,
    MarketDataBatch,
    MarketDataRequest,
    MarketTimeframe,
)

_NOW = datetime(2026, 12, 28, 12, 0, tzinfo=UTC)
_START = _NOW - timedelta(minutes=20)
_CURRENT = _NOW - timedelta(minutes=5)
_REQUEST = MarketDataRequest("EURUSD.a", MarketTimeframe.M5, _START, _NOW)


class FakeMarketApi:
    TIMEFRAME_M5 = 5

    def __init__(self) -> None:
        self.rates: object | None = [make_rate(_START), make_rate(_CURRENT)]
        self.current: object | None = [{"time": int(_CURRENT.timestamp())}]
        self.range_error: Exception | None = None
        self.current_error: Exception | None = None
        self.initialize_error: Exception | None = None
        self.initialize_result = True
        self.last_error_error: Exception | None = None
        self.shutdown_error: Exception | None = None
        self.initialize_calls: list[tuple[tuple[object, ...], dict[str, object]]] = []
        self.range_calls: list[tuple[object, ...]] = []
        self.current_calls: list[tuple[object, ...]] = []
        self.shutdown_calls = 0
        self.active = False

    def initialize(self, *args: object, **kwargs: object) -> bool:
        self.initialize_calls.append((args, kwargs))
        if self.initialize_error is not None:
            raise self.initialize_error
        if self.initialize_result is not True:
            return False
        self.active = True
        return True

    def shutdown(self) -> None:
        self.shutdown_calls += 1
        self.active = False
        if self.shutdown_error is not None:
            raise self.shutdown_error

    def last_error(self) -> object:
        if not self.active:
            raise AssertionError("last_error called outside the shared session")
        if self.last_error_error is not None:
            raise self.last_error_error
        return (-1, "fake MT5 error")

    def copy_rates_range(
        self,
        symbol: str,
        timeframe: int,
        date_from: datetime,
        date_to: datetime,
    ) -> object | None:
        if not self.active:
            raise AssertionError("copy_rates_range called outside the shared session")
        self.range_calls.append((symbol, timeframe, date_from, date_to))
        if self.range_error is not None:
            raise self.range_error
        return self.rates

    def copy_rates_from_pos(
        self,
        symbol: str,
        timeframe: int,
        start_pos: int,
        count: int,
    ) -> object | None:
        if not self.active:
            raise AssertionError("copy_rates_from_pos called outside the shared session")
        self.current_calls.append((symbol, timeframe, start_pos, count))
        if self.current_error is not None:
            raise self.current_error
        return self.current


def make_rate(open_time: datetime) -> dict[str, object]:
    return {
        "time": int(open_time.timestamp()),
        "open": 1.10000,
        "high": 1.10100,
        "low": 1.09900,
        "close": 1.10050,
        "tick_volume": 100,
        "spread": 12,
        "real_volume": 0,
    }


def make_adapter(
    api: FakeMarketApi,
    clock: object = _NOW,
) -> MetaTrader5MarketDataObservationAdapter:
    return MetaTrader5MarketDataObservationAdapter(
        api=api,
        session_owner=MetaTrader5SessionOwner("C:/MT5/terminal64.exe", 2500),
        clock=cast("object", lambda: clock),
    )


class StructuredRow:
    def __init__(self, values: dict[str, object]) -> None:
        self.values = values

    def __getitem__(self, name: str) -> object:
        return self.values[name]


class BrokenStructuredRow:
    def __getitem__(self, _name: str) -> object:
        raise TypeError("broken row access")


class NonCallableGetter:
    __getitem__ = 1


class NullOffsetTimezone(tzinfo):
    def utcoffset(self, _dt: datetime | None) -> timedelta | None:
        return None


class BadReal(float):
    def __str__(self) -> str:
        return "not-a-decimal"


def test_adapter_returns_ordered_source_bars_and_preserves_source_fields() -> None:
    api = FakeMarketApi()

    batch = make_adapter(api).observe_bars(_REQUEST)

    assert isinstance(batch, MarketDataBatch)
    assert batch.request.symbol == "EURUSD.a"
    assert batch.returned_count == 2
    assert batch.actual_first_open_time_utc == _START
    assert batch.actual_last_open_time_utc == _CURRENT
    assert batch.completion_evidence is CompletionEvidence.IDENTIFIED
    assert batch.current_bar_open_time_utc == _CURRENT
    assert batch.bars[0].completion is BarCompletion.CLOSED
    assert batch.bars[1].completion is BarCompletion.PROVISIONAL
    assert batch.bars[0].open == Decimal("1.1")
    assert batch.bars[0].tick_volume == 100
    assert batch.bars[0].real_volume == 0
    assert batch.bars[0].spread_points == 12
    assert batch.bars[0].open_time_utc == _START
    assert api.initialize_calls == [(("C:/MT5/terminal64.exe",), {"timeout": 2500})]
    assert api.range_calls == [("EURUSD.a", 5, _START, _NOW)]
    assert api.current_calls == [("EURUSD.a", 5, 0, 1)]
    assert api.shutdown_calls == 1
    assert api.active is False


def test_adapter_accepts_numpy_style_named_rows() -> None:
    api = FakeMarketApi()
    api.rates = [StructuredRow(make_rate(_START))]
    api.current = [StructuredRow({"time": int(_CURRENT.timestamp())})]

    batch = make_adapter(api).observe_bars(_REQUEST)

    assert batch.returned_count == 1
    assert batch.bars[0].completion is BarCompletion.CLOSED


def test_adapter_accepts_empty_history_without_fabricating_bars() -> None:
    api = FakeMarketApi()
    api.rates = []

    batch = make_adapter(api).observe_bars(_REQUEST)

    assert batch.bars == ()
    assert batch.returned_count == 0
    assert batch.actual_first_open_time_utc is None
    assert batch.actual_last_open_time_utc is None
    assert batch.completion_evidence is CompletionEvidence.IDENTIFIED


@pytest.mark.parametrize(
    ("current", "current_error", "evidence"),
    [
        (None, None, CompletionEvidence.UNAVAILABLE),
        ([], None, CompletionEvidence.UNAVAILABLE),
        ([{"bad": 1}], None, CompletionEvidence.MALFORMED),
        ([{"time": True}], None, CompletionEvidence.MALFORMED),
        ([{"time": 1.5}], None, CompletionEvidence.MALFORMED),
        (
            [{"time": int((_NOW + timedelta(minutes=1)).timestamp())}],
            None,
            CompletionEvidence.MALFORMED,
        ),
        (
            [{"time": int(_CURRENT.timestamp())}, {"time": int(_CURRENT.timestamp())}],
            None,
            CompletionEvidence.MALFORMED,
        ),
        (None, RuntimeError("current bar query failed"), CompletionEvidence.UNAVAILABLE),
        ("bad", None, CompletionEvidence.MALFORMED),
    ],
)
def test_current_bar_evidence_failures_never_mark_bars_closed(
    current: object | None,
    current_error: Exception | None,
    evidence: CompletionEvidence,
) -> None:
    api = FakeMarketApi()
    api.current = current
    api.current_error = current_error

    batch = make_adapter(api).observe_bars(_REQUEST)

    assert batch.completion_evidence is evidence
    assert batch.current_bar_open_time_utc is None
    assert batch.completion_diagnostic is not None
    assert batch.history_coverage is HistoryCoverage.UNKNOWN
    assert all(bar.completion is BarCompletion.UNKNOWN for bar in batch.bars)
    assert api.shutdown_calls == 1


def test_history_row_after_current_marker_invalidates_completion_evidence() -> None:
    api = FakeMarketApi()
    api.rates = [make_rate(_START), make_rate(_NOW - timedelta(minutes=2))]
    api.current = [{"time": int(_CURRENT.timestamp())}]

    batch = make_adapter(api).observe_bars(_REQUEST)

    assert batch.completion_evidence is CompletionEvidence.MALFORMED
    assert batch.current_bar_open_time_utc is None
    assert batch.completion_diagnostic == "history contains a bar later than the current bar marker"
    assert all(bar.completion is BarCompletion.UNKNOWN for bar in batch.bars)


def test_current_marker_can_be_after_requested_history_range() -> None:
    api = FakeMarketApi()
    api.rates = [make_rate(_START)]
    api.current = [{"time": int((_NOW + timedelta(minutes=5)).timestamp())}]
    adapter = make_adapter(api, _NOW + timedelta(minutes=10))

    batch = adapter.observe_bars(_REQUEST)

    assert batch.completion_evidence is CompletionEvidence.IDENTIFIED
    assert batch.bars[0].completion is BarCompletion.CLOSED


def test_adapter_wraps_history_api_exception_and_shuts_down() -> None:
    api = FakeMarketApi()
    api.range_error = RuntimeError("native history failure")

    with pytest.raises(MetaTrader5MarketDataError, match="copy_rates_range raised"):
        make_adapter(api).observe_bars(_REQUEST)

    assert api.shutdown_calls == 1
    assert api.active is False


def test_adapter_reports_none_history_response_with_mt5_last_error() -> None:
    api = FakeMarketApi()
    api.rates = None

    with pytest.raises(MetaTrader5MarketDataError, match="fake MT5 error"):
        make_adapter(api).observe_bars(_REQUEST)

    assert api.shutdown_calls == 1


def test_adapter_reports_unavailable_last_error_without_masking_history_failure() -> None:
    api = FakeMarketApi()
    api.rates = None
    api.last_error_error = RuntimeError("diagnostic failed")

    with pytest.raises(MetaTrader5MarketDataError, match="unavailable"):
        make_adapter(api).observe_bars(_REQUEST)

    assert api.shutdown_calls == 1


@pytest.mark.parametrize("raw", ["bad", b"bad", bytearray(b"bad"), {"time": 1}, object()])
def test_adapter_rejects_invalid_history_containers(raw: object) -> None:
    api = FakeMarketApi()
    api.rates = raw

    with pytest.raises(MetaTrader5MarketDataError):
        make_adapter(api).observe_bars(_REQUEST)

    assert api.shutdown_calls == 1


def test_adapter_rejects_history_row_without_named_field_access() -> None:
    api = FakeMarketApi()
    api.rates = [object()]

    with pytest.raises(MetaTrader5MarketDataError, match="does not support named fields"):
        make_adapter(api).observe_bars(_REQUEST)


def test_adapter_wraps_structured_row_field_access_failure() -> None:
    api = FakeMarketApi()
    api.rates = [BrokenStructuredRow()]

    with pytest.raises(MetaTrader5MarketDataError, match="missing field"):
        make_adapter(api).observe_bars(_REQUEST)


def test_adapter_rejects_missing_mapping_field() -> None:
    api = FakeMarketApi()
    row = make_rate(_START)
    del row["close"]
    api.rates = [row]

    with pytest.raises(MetaTrader5MarketDataError, match="close"):
        make_adapter(api).observe_bars(_REQUEST)


@pytest.mark.parametrize("value", [True, 1.5, "123"])
def test_adapter_rejects_non_integer_bar_timestamps(value: object) -> None:
    api = FakeMarketApi()
    row = make_rate(_START)
    row["time"] = value
    api.rates = [row]

    with pytest.raises(MetaTrader5MarketDataError, match="integer UTC epoch"):
        make_adapter(api).observe_bars(_REQUEST)


def test_adapter_rejects_epoch_timestamp_outside_datetime_range() -> None:
    api = FakeMarketApi()
    row = make_rate(_START)
    row["time"] = 10**100
    api.rates = [row]

    with pytest.raises(MetaTrader5MarketDataError, match="outside the supported range"):
        make_adapter(api).observe_bars(_REQUEST)


@pytest.mark.parametrize("value", ["1.1", True, None, object()])
def test_adapter_rejects_non_real_price_values(value: object) -> None:
    api = FakeMarketApi()
    row = make_rate(_START)
    row["open"] = value
    api.rates = [row]

    with pytest.raises(MetaTrader5MarketDataError, match="real numeric value"):
        make_adapter(api).observe_bars(_REQUEST)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_adapter_rejects_non_finite_price_values(value: float) -> None:
    api = FakeMarketApi()
    row = make_rate(_START)
    row["open"] = value
    api.rates = [row]

    with pytest.raises(MetaTrader5MarketDataError, match="must be finite"):
        make_adapter(api).observe_bars(_REQUEST)


def test_adapter_rejects_real_value_that_cannot_be_converted_to_decimal() -> None:
    api = FakeMarketApi()
    row = make_rate(_START)
    row["open"] = BadReal(1.1)
    api.rates = [row]

    with pytest.raises(MetaTrader5MarketDataError, match="cannot be converted"):
        make_adapter(api).observe_bars(_REQUEST)


@pytest.mark.parametrize("field", ["tick_volume", "spread", "real_volume"])
@pytest.mark.parametrize("value", [True, 1.5, "10"])
def test_adapter_rejects_non_integer_volume_or_spread(field: str, value: object) -> None:
    api = FakeMarketApi()
    row = make_rate(_START)
    row[field] = value
    api.rates = [row]

    with pytest.raises(MetaTrader5MarketDataError, match="must be an integer"):
        make_adapter(api).observe_bars(_REQUEST)


@pytest.mark.parametrize("field", ["tick_volume", "spread", "real_volume"])
def test_adapter_rejects_negative_volume_or_spread(field: str) -> None:
    api = FakeMarketApi()
    row = make_rate(_START)
    row[field] = -1
    api.rates = [row]

    with pytest.raises(MetaTrader5MarketDataError, match="must be non-negative"):
        make_adapter(api).observe_bars(_REQUEST)


def test_adapter_rejects_ohlc_inconsistency() -> None:
    api = FakeMarketApi()
    row = make_rate(_START)
    row["high"] = 1.0
    api.rates = [row]

    with pytest.raises(MetaTrader5MarketDataError, match="observation contract"):
        make_adapter(api).observe_bars(_REQUEST)


@pytest.mark.parametrize(
    "rates",
    [
        [make_rate(_START), make_rate(_START)],
        [make_rate(_CURRENT), make_rate(_START)],
        [make_rate(_START - timedelta(minutes=1))],
    ],
)
def test_adapter_rejects_duplicate_out_of_order_or_out_of_range_bars(
    rates: list[dict[str, object]],
) -> None:
    api = FakeMarketApi()
    api.rates = rates

    with pytest.raises(MetaTrader5MarketDataError, match="observation contract"):
        make_adapter(api).observe_bars(_REQUEST)

    assert api.shutdown_calls == 1


def test_adapter_rejects_missing_timeframe_constant_before_opening_session() -> None:
    api = FakeMarketApi()
    api.TIMEFRAME_M5 = None

    with pytest.raises(MetaTrader5MarketDataError, match="TIMEFRAME_M5"):
        make_adapter(api).observe_bars(_REQUEST)

    assert api.initialize_calls == []
    assert api.shutdown_calls == 0


def test_adapter_rejects_boolean_timeframe_constant() -> None:
    api = FakeMarketApi()
    api.TIMEFRAME_M5 = True

    with pytest.raises(MetaTrader5MarketDataError, match="TIMEFRAME_M5"):
        make_adapter(api).observe_bars(_REQUEST)


def test_adapter_rejects_invalid_request_before_opening_session() -> None:
    api = FakeMarketApi()

    with pytest.raises(TypeError, match="MarketDataRequest"):
        make_adapter(api).observe_bars(cast("MarketDataRequest", object()))

    assert api.initialize_calls == []


def test_adapter_rejects_missing_api() -> None:
    with pytest.raises(TypeError, match="api must be supplied"):
        MetaTrader5MarketDataObservationAdapter(
            api=cast("FakeMarketApi", None),
            session_owner=MetaTrader5SessionOwner(),
        )


def test_adapter_rejects_invalid_session_owner() -> None:
    with pytest.raises(TypeError, match="session_owner"):
        MetaTrader5MarketDataObservationAdapter(
            api=FakeMarketApi(),
            session_owner=cast("MetaTrader5SessionOwner", object()),
        )


def test_adapter_rejects_non_callable_clock() -> None:
    with pytest.raises(TypeError, match="clock must be callable"):
        MetaTrader5MarketDataObservationAdapter(
            api=FakeMarketApi(),
            session_owner=MetaTrader5SessionOwner(),
            clock=cast("object", 123),
        )


def test_adapter_wraps_clock_exception_and_shuts_down() -> None:
    api = FakeMarketApi()

    def broken_clock() -> datetime:
        raise RuntimeError("clock failure")

    with pytest.raises(MetaTrader5MarketDataError, match="clock failed"):
        MetaTrader5MarketDataObservationAdapter(
            api=api,
            session_owner=MetaTrader5SessionOwner(),
            clock=broken_clock,
        ).observe_bars(_REQUEST)

    assert api.shutdown_calls == 1


@pytest.mark.parametrize(
    "clock_value",
    [
        "now",
        _NOW.replace(tzinfo=None),
        datetime(2026, 12, 28, 12, tzinfo=NullOffsetTimezone()),
    ],
)
def test_adapter_rejects_invalid_clock_result(clock_value: object) -> None:
    api = FakeMarketApi()

    with pytest.raises(MetaTrader5MarketDataError, match="clock"):
        make_adapter(api, clock_value).observe_bars(_REQUEST)

    assert api.shutdown_calls == 1


def test_adapter_normalizes_clock_result_to_utc() -> None:
    api = FakeMarketApi()
    local_clock = datetime(2026, 12, 28, 14, 0, tzinfo=timezone(timedelta(hours=2)))

    batch = make_adapter(api, local_clock).observe_bars(_REQUEST)

    assert batch.retrieved_at_utc == _NOW


def test_adapter_uses_utc_now_when_no_clock_is_injected() -> None:
    api = FakeMarketApi()
    adapter = MetaTrader5MarketDataObservationAdapter(
        api=api,
        session_owner=MetaTrader5SessionOwner(),
    )

    batch = adapter.observe_bars(_REQUEST)

    assert batch.retrieved_at_utc.tzinfo is UTC


def test_adapter_marks_all_bars_unknown_if_current_query_raises() -> None:
    api = FakeMarketApi()
    api.current_error = RuntimeError("current bar unavailable")

    batch = make_adapter(api).observe_bars(_REQUEST)

    assert batch.completion_evidence is CompletionEvidence.UNAVAILABLE
    assert all(bar.completion is BarCompletion.UNKNOWN for bar in batch.bars)
    assert api.shutdown_calls == 1


def test_adapter_marks_all_bars_unknown_if_current_query_returns_none() -> None:
    api = FakeMarketApi()
    api.current = None

    batch = make_adapter(api).observe_bars(_REQUEST)

    assert batch.completion_evidence is CompletionEvidence.UNAVAILABLE
    assert all(bar.completion is BarCompletion.UNKNOWN for bar in batch.bars)


def test_adapter_uses_generator_history_without_reordering_it() -> None:
    api = FakeMarketApi()
    api.rates = (row for row in [make_rate(_START), make_rate(_CURRENT)])

    batch = make_adapter(api).observe_bars(_REQUEST)

    assert [bar.open_time_utc for bar in batch.bars] == [_START, _CURRENT]


def test_materialize_rows_rejects_none_directly() -> None:
    with pytest.raises(MetaTrader5MarketDataError, match="returned None"):
        _materialize_rows(None, "test source")


def test_read_row_field_rejects_non_callable_getter() -> None:
    with pytest.raises(MetaTrader5MarketDataError, match="does not support named fields"):
        _read_row_field(NonCallableGetter(), "time")


def test_identify_current_bar_reports_none_response_directly() -> None:
    evidence, current_open, diagnostic = _identify_current_bar(None, _NOW)

    assert evidence is CompletionEvidence.UNAVAILABLE
    assert current_open is None
    assert diagnostic == "copy_rates_from_pos returned None"
