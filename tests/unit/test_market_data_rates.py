from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone, tzinfo
from decimal import Decimal

import pytest

from metatrader.application.ports.market_data_observation import MarketDataObservationPort
from metatrader.domain.market_data.rates import (
    BarCompletion,
    CompletionEvidence,
    HistoryCoverage,
    MarketDataBatch,
    MarketDataRequest,
    MarketTimeframe,
    SourceBarObservation,
)

_NOW = datetime(2026, 12, 28, 12, 0, tzinfo=UTC)
_START = _NOW - timedelta(hours=2)
_REQUEST = MarketDataRequest(" EURUSD.a ", MarketTimeframe.M5, _START, _NOW)


class NullOffsetTimezone(tzinfo):
    def utcoffset(self, _dt: datetime | None) -> timedelta | None:
        return None


def make_bar(
    *,
    open_time: datetime = _START,
    completion: BarCompletion = BarCompletion.UNKNOWN,
    retrieved_at: datetime = _NOW,
    symbol: str = "EURUSD.a",
    timeframe: MarketTimeframe = MarketTimeframe.M5,
) -> SourceBarObservation:
    return SourceBarObservation(
        symbol=symbol,
        timeframe=timeframe,
        open_time_utc=open_time,
        open=Decimal("1.10000"),
        high=Decimal("1.10100"),
        low=Decimal("1.09900"),
        close=Decimal("1.10050"),
        tick_volume=100,
        spread_points=12,
        real_volume=0,
        completion=completion,
        retrieved_at_utc=retrieved_at,
    )


def test_market_timeframe_contains_supported_native_periods() -> None:
    assert {item.value for item in MarketTimeframe} == {
        "M1",
        "M2",
        "M3",
        "M4",
        "M5",
        "M6",
        "M10",
        "M12",
        "M15",
        "M20",
        "M30",
        "H1",
        "H2",
        "H3",
        "H4",
        "H6",
        "H8",
        "H12",
        "D1",
        "W1",
        "MN1",
    }


def test_request_normalizes_symbol_and_aware_times_to_utc() -> None:
    local_zone = timezone(timedelta(hours=2))
    local_start = datetime(2026, 12, 28, 12, 0, tzinfo=local_zone)
    local_end = datetime(2026, 12, 28, 14, 0, tzinfo=local_zone)

    request = MarketDataRequest(" EURUSD.a ", MarketTimeframe.M5, local_start, local_end)

    assert request.symbol == "EURUSD.a"
    assert request.from_utc == _START
    assert request.to_utc == _NOW
    assert request.from_utc.tzinfo is UTC


@pytest.mark.parametrize("symbol", [None, 42, True])
def test_request_rejects_non_text_symbol(symbol: object) -> None:
    with pytest.raises(TypeError, match="symbol must be text"):
        MarketDataRequest(symbol, MarketTimeframe.M5, _START, _NOW)  # type: ignore[arg-type]


@pytest.mark.parametrize("symbol", ["", " ", "   "])
def test_request_rejects_blank_symbol(symbol: str) -> None:
    with pytest.raises(ValueError, match="symbol must not be empty"):
        MarketDataRequest(symbol, MarketTimeframe.M5, _START, _NOW)


def test_request_rejects_unknown_timeframe() -> None:
    with pytest.raises(TypeError, match="MarketTimeframe"):
        MarketDataRequest("EURUSD.a", "M5", _START, _NOW)  # type: ignore[arg-type]


@pytest.mark.parametrize("value", [None, "2026-12-28T10:00:00", 123])
def test_request_rejects_non_datetime_range_values(value: object) -> None:
    with pytest.raises(TypeError, match="must be a datetime"):
        MarketDataRequest("EURUSD.a", MarketTimeframe.M5, value, _NOW)  # type: ignore[arg-type]


def test_request_rejects_naive_start_time() -> None:
    with pytest.raises(ValueError, match="from_utc must be timezone-aware"):
        MarketDataRequest("EURUSD.a", MarketTimeframe.M5, _START.replace(tzinfo=None), _NOW)


def test_request_rejects_timezone_with_no_utc_offset() -> None:
    invalid_time = datetime(2026, 12, 28, 10, 0, tzinfo=NullOffsetTimezone())

    with pytest.raises(ValueError, match="from_utc must be timezone-aware"):
        MarketDataRequest("EURUSD.a", MarketTimeframe.M5, invalid_time, _NOW)


def test_request_rejects_naive_end_time() -> None:
    with pytest.raises(ValueError, match="to_utc must be timezone-aware"):
        MarketDataRequest("EURUSD.a", MarketTimeframe.M5, _START, _NOW.replace(tzinfo=None))


def test_request_rejects_inverted_time_range() -> None:
    with pytest.raises(ValueError, match="not be later"):
        MarketDataRequest("EURUSD.a", MarketTimeframe.M5, _NOW, _START)


def test_source_bar_accepts_zero_real_volume_without_conflating_tick_volume() -> None:
    bar = make_bar()

    assert bar.tick_volume == 100
    assert bar.real_volume == 0
    assert bar.spread_points == 12
    assert bar.open_time_utc == _START


@pytest.mark.parametrize("symbol", [None, 42])
def test_source_bar_rejects_non_text_symbol(symbol: object) -> None:
    with pytest.raises(TypeError, match="symbol must be text"):
        make_bar(symbol=symbol)  # type: ignore[arg-type]


def test_source_bar_rejects_blank_symbol() -> None:
    with pytest.raises(ValueError, match="symbol must not be empty"):
        make_bar(symbol="  ")


def test_source_bar_rejects_unknown_timeframe() -> None:
    with pytest.raises(TypeError, match="MarketTimeframe"):
        make_bar(timeframe="M5")  # type: ignore[arg-type]


def test_source_bar_rejects_unknown_completion() -> None:
    with pytest.raises(TypeError, match="BarCompletion"):
        make_bar(completion="closed")  # type: ignore[arg-type]


@pytest.mark.parametrize("field", ["open_time_utc", "retrieved_at_utc"])
def test_source_bar_rejects_naive_timestamps(field: str) -> None:
    values = {"open_time": _START, "retrieved_at": _NOW}
    values["open_time" if field == "open_time_utc" else "retrieved_at"] = _START.replace(
        tzinfo=None
    )
    with pytest.raises(ValueError, match="timezone-aware"):
        make_bar(**values)


def test_source_bar_rejects_non_datetime_timestamp() -> None:
    with pytest.raises(TypeError, match="must be a datetime"):
        make_bar(open_time="not a datetime")  # type: ignore[arg-type]


def test_source_bar_rejects_open_time_after_retrieval() -> None:
    with pytest.raises(ValueError, match="later than retrieved_at"):
        make_bar(open_time=_NOW + timedelta(seconds=1))


@pytest.mark.parametrize("field", ["open", "high", "low", "close"])
def test_source_bar_rejects_non_decimal_price(field: str) -> None:
    values = {
        "open": Decimal("1.1"),
        "high": Decimal("1.2"),
        "low": Decimal("1.0"),
        "close": Decimal("1.15"),
    }
    values[field] = 1.1
    with pytest.raises(TypeError, match="must be a Decimal"):
        SourceBarObservation(
            symbol="EURUSD.a",
            timeframe=MarketTimeframe.M5,
            open_time_utc=_START,
            tick_volume=1,
            spread_points=1,
            real_volume=1,
            completion=BarCompletion.UNKNOWN,
            retrieved_at_utc=_NOW,
            **values,  # type: ignore[arg-type]
        )


@pytest.mark.parametrize("price", [Decimal("NaN"), Decimal("Infinity"), Decimal("-Infinity")])
def test_source_bar_rejects_non_finite_price(price: Decimal) -> None:
    with pytest.raises(ValueError, match="must be finite"):
        SourceBarObservation(
            symbol="EURUSD.a",
            timeframe=MarketTimeframe.M5,
            open_time_utc=_START,
            open=price,
            high=Decimal("1.2"),
            low=Decimal("1.0"),
            close=Decimal("1.1"),
            tick_volume=1,
            spread_points=1,
            real_volume=1,
            completion=BarCompletion.UNKNOWN,
            retrieved_at_utc=_NOW,
        )


@pytest.mark.parametrize(
    ("high", "low", "message"),
    [
        (Decimal("1.1"), Decimal("1.0"), "low <= open/close <= high"),
        (Decimal("1.3"), Decimal("1.15"), "low <= open/close <= high"),
    ],
)
def test_source_bar_rejects_inconsistent_ohlc(high: Decimal, low: Decimal, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        SourceBarObservation(
            symbol="EURUSD.a",
            timeframe=MarketTimeframe.M5,
            open_time_utc=_START,
            open=Decimal("1.12"),
            high=high,
            low=low,
            close=Decimal("1.18"),
            tick_volume=1,
            spread_points=1,
            real_volume=1,
            completion=BarCompletion.UNKNOWN,
            retrieved_at_utc=_NOW,
        )


@pytest.mark.parametrize("field", ["tick_volume", "spread_points", "real_volume"])
@pytest.mark.parametrize("value", [True, 1.5, "1"])
def test_source_bar_rejects_non_integer_quantities(field: str, value: object) -> None:
    values = {"tick_volume": 1, "spread_points": 1, "real_volume": 1}
    values[field] = value
    with pytest.raises(TypeError, match="must be an integer"):
        SourceBarObservation(
            symbol="EURUSD.a",
            timeframe=MarketTimeframe.M5,
            open_time_utc=_START,
            open=Decimal("1.1"),
            high=Decimal("1.2"),
            low=Decimal("1.0"),
            close=Decimal("1.15"),
            completion=BarCompletion.UNKNOWN,
            retrieved_at_utc=_NOW,
            **values,  # type: ignore[arg-type]
        )


@pytest.mark.parametrize("field", ["tick_volume", "spread_points", "real_volume"])
def test_source_bar_rejects_negative_quantities(field: str) -> None:
    values = {"tick_volume": 1, "spread_points": 1, "real_volume": 1}
    values[field] = -1
    with pytest.raises(ValueError, match="must be non-negative"):
        SourceBarObservation(
            symbol="EURUSD.a",
            timeframe=MarketTimeframe.M5,
            open_time_utc=_START,
            open=Decimal("1.1"),
            high=Decimal("1.2"),
            low=Decimal("1.0"),
            close=Decimal("1.15"),
            completion=BarCompletion.UNKNOWN,
            retrieved_at_utc=_NOW,
            **values,  # type: ignore[arg-type]
        )


def test_batch_accepts_closed_and_provisional_bars_from_current_marker() -> None:
    current_open = _START + timedelta(hours=1)
    bars = (
        make_bar(open_time=_START, completion=BarCompletion.CLOSED),
        make_bar(
            open_time=current_open,
            completion=BarCompletion.PROVISIONAL,
        ),
    )
    batch = MarketDataBatch(
        request=_REQUEST,
        bars=bars,
        retrieved_at_utc=_NOW,
        completion_evidence=CompletionEvidence.IDENTIFIED,
        current_bar_open_time_utc=current_open,
    )

    assert batch.returned_count == 2
    assert batch.actual_first_open_time_utc == _START
    assert batch.actual_last_open_time_utc == current_open


def test_batch_keeps_all_completion_unknown_when_current_marker_unavailable() -> None:
    batch = MarketDataBatch(
        request=_REQUEST,
        bars=(make_bar(),),
        retrieved_at_utc=_NOW,
        completion_evidence=CompletionEvidence.UNAVAILABLE,
    )

    assert batch.bars[0].completion is BarCompletion.UNKNOWN
    assert batch.current_bar_open_time_utc is None


def test_batch_keeps_all_completion_unknown_when_marker_is_malformed() -> None:
    batch = MarketDataBatch(
        request=_REQUEST,
        bars=(make_bar(),),
        retrieved_at_utc=_NOW,
        completion_evidence=CompletionEvidence.MALFORMED,
    )

    assert batch.bars[0].completion is BarCompletion.UNKNOWN


def test_empty_batch_has_no_actual_range() -> None:
    batch = MarketDataBatch(
        request=_REQUEST,
        bars=(),
        retrieved_at_utc=_NOW,
        completion_evidence=CompletionEvidence.UNAVAILABLE,
    )

    assert batch.returned_count == 0
    assert batch.actual_first_open_time_utc is None
    assert batch.actual_last_open_time_utc is None


def test_batch_rejects_invalid_request() -> None:
    with pytest.raises(TypeError, match="MarketDataRequest"):
        MarketDataBatch(
            request="request",  # type: ignore[arg-type]
            bars=(),
            retrieved_at_utc=_NOW,
            completion_evidence=CompletionEvidence.UNAVAILABLE,
        )


def test_batch_rejects_non_tuple_bars() -> None:
    with pytest.raises(TypeError, match="bars must be a tuple"):
        MarketDataBatch(
            request=_REQUEST,
            bars=[],  # type: ignore[arg-type]
            retrieved_at_utc=_NOW,
            completion_evidence=CompletionEvidence.UNAVAILABLE,
        )


def test_batch_rejects_invalid_completion_evidence() -> None:
    with pytest.raises(TypeError, match="CompletionEvidence"):
        MarketDataBatch(
            request=_REQUEST,
            bars=(),
            retrieved_at_utc=_NOW,
            completion_evidence="unknown",  # type: ignore[arg-type]
        )


def test_batch_rejects_naive_retrieval_timestamp() -> None:
    with pytest.raises(ValueError, match="retrieved_at_utc must be timezone-aware"):
        MarketDataBatch(
            request=_REQUEST,
            bars=(),
            retrieved_at_utc=_NOW.replace(tzinfo=None),
            completion_evidence=CompletionEvidence.UNAVAILABLE,
        )


def test_batch_rejects_non_datetime_retrieval_timestamp() -> None:
    with pytest.raises(TypeError, match="must be a datetime"):
        MarketDataBatch(
            request=_REQUEST,
            bars=(),
            retrieved_at_utc="now",  # type: ignore[arg-type]
            completion_evidence=CompletionEvidence.UNAVAILABLE,
        )


def test_batch_rejects_naive_current_bar_timestamp() -> None:
    with pytest.raises(ValueError, match="current_bar_open_time_utc must be timezone-aware"):
        MarketDataBatch(
            request=_REQUEST,
            bars=(),
            retrieved_at_utc=_NOW,
            completion_evidence=CompletionEvidence.IDENTIFIED,
            current_bar_open_time_utc=_START.replace(tzinfo=None),
        )


def test_batch_rejects_current_bar_after_retrieval_time() -> None:
    with pytest.raises(ValueError, match="later than retrieval"):
        MarketDataBatch(
            request=_REQUEST,
            bars=(),
            retrieved_at_utc=_NOW,
            completion_evidence=CompletionEvidence.IDENTIFIED,
            current_bar_open_time_utc=_NOW + timedelta(seconds=1),
        )


def test_batch_requires_marker_when_completion_is_identified() -> None:
    with pytest.raises(ValueError, match="requires a current bar open time"):
        MarketDataBatch(
            request=_REQUEST,
            bars=(),
            retrieved_at_utc=_NOW,
            completion_evidence=CompletionEvidence.IDENTIFIED,
        )


def test_batch_rejects_marker_without_identified_evidence() -> None:
    with pytest.raises(ValueError, match="requires identified completion evidence"):
        MarketDataBatch(
            request=_REQUEST,
            bars=(),
            retrieved_at_utc=_NOW,
            completion_evidence=CompletionEvidence.UNAVAILABLE,
            current_bar_open_time_utc=_START,
        )


def test_batch_rejects_non_observation_item() -> None:
    with pytest.raises(TypeError, match="SourceBarObservation"):
        MarketDataBatch(
            request=_REQUEST,
            bars=(object(),),  # type: ignore[arg-type]
            retrieved_at_utc=_NOW,
            completion_evidence=CompletionEvidence.UNAVAILABLE,
        )


def test_batch_rejects_symbol_mismatch() -> None:
    with pytest.raises(ValueError, match="symbol does not match"):
        MarketDataBatch(
            request=_REQUEST,
            bars=(make_bar(symbol="EURUSD"),),
            retrieved_at_utc=_NOW,
            completion_evidence=CompletionEvidence.UNAVAILABLE,
        )


def test_batch_rejects_timeframe_mismatch() -> None:
    with pytest.raises(ValueError, match="timeframe does not match"):
        MarketDataBatch(
            request=_REQUEST,
            bars=(make_bar(timeframe=MarketTimeframe.H1),),
            retrieved_at_utc=_NOW,
            completion_evidence=CompletionEvidence.UNAVAILABLE,
        )


def test_batch_rejects_bar_outside_requested_range() -> None:
    with pytest.raises(ValueError, match="outside the requested range"):
        MarketDataBatch(
            request=_REQUEST,
            bars=(make_bar(open_time=_START - timedelta(seconds=1)),),
            retrieved_at_utc=_NOW,
            completion_evidence=CompletionEvidence.UNAVAILABLE,
        )


def test_batch_rejects_bar_retrieval_timestamp_mismatch() -> None:
    with pytest.raises(ValueError, match="share the batch retrieval timestamp"):
        MarketDataBatch(
            request=_REQUEST,
            bars=(make_bar(retrieved_at=_NOW - timedelta(seconds=1)),),
            retrieved_at_utc=_NOW,
            completion_evidence=CompletionEvidence.UNAVAILABLE,
        )


def test_batch_rejects_duplicate_bar_open_times() -> None:
    bar = make_bar()
    with pytest.raises(ValueError, match="strictly increasing"):
        MarketDataBatch(
            request=_REQUEST,
            bars=(bar, bar),
            retrieved_at_utc=_NOW,
            completion_evidence=CompletionEvidence.UNAVAILABLE,
        )


def test_batch_rejects_out_of_order_bar_open_times() -> None:
    later = _START + timedelta(minutes=5)
    bars = (make_bar(open_time=later), make_bar(open_time=_START))
    with pytest.raises(ValueError, match="strictly increasing"):
        MarketDataBatch(
            request=_REQUEST,
            bars=bars,
            retrieved_at_utc=_NOW,
            completion_evidence=CompletionEvidence.UNAVAILABLE,
        )


def test_batch_rejects_bar_after_current_marker() -> None:
    current_open = _START
    later = current_open + timedelta(minutes=5)
    with pytest.raises(ValueError, match="later than the current bar marker"):
        MarketDataBatch(
            request=_REQUEST,
            bars=(make_bar(open_time=later, completion=BarCompletion.UNKNOWN),),
            retrieved_at_utc=_NOW,
            completion_evidence=CompletionEvidence.IDENTIFIED,
            current_bar_open_time_utc=current_open,
        )


@pytest.mark.parametrize(
    ("open_time", "completion"),
    [
        (_START, BarCompletion.PROVISIONAL),
        (_START, BarCompletion.UNKNOWN),
        (_START + timedelta(minutes=5), BarCompletion.CLOSED),
        (_START + timedelta(minutes=5), BarCompletion.UNKNOWN),
    ],
)
def test_batch_rejects_completion_inconsistent_with_current_marker(
    open_time: datetime, completion: BarCompletion
) -> None:
    with pytest.raises(ValueError, match="completion conflicts"):
        MarketDataBatch(
            request=_REQUEST,
            bars=(make_bar(open_time=open_time, completion=completion),),
            retrieved_at_utc=_NOW,
            completion_evidence=CompletionEvidence.IDENTIFIED,
            current_bar_open_time_utc=_START + timedelta(minutes=5),
        )


def test_market_data_port_exposes_read_only_observation_operation() -> None:
    assert callable(MarketDataObservationPort.observe_bars)


def test_batch_defaults_history_coverage_to_unknown() -> None:
    batch = MarketDataBatch(
        request=_REQUEST,
        bars=(),
        retrieved_at_utc=_NOW,
        completion_evidence=CompletionEvidence.UNAVAILABLE,
    )

    assert batch.history_coverage is HistoryCoverage.UNKNOWN


def test_batch_rejects_invalid_history_coverage() -> None:
    with pytest.raises(TypeError, match="HistoryCoverage"):
        MarketDataBatch(
            request=_REQUEST,
            bars=(),
            retrieved_at_utc=_NOW,
            completion_evidence=CompletionEvidence.UNAVAILABLE,
            history_coverage="complete",  # type: ignore[arg-type]
        )


@pytest.mark.parametrize("diagnostic", [None, "current marker unavailable"])
def test_batch_accepts_optional_completion_diagnostic(diagnostic: str | None) -> None:
    batch = MarketDataBatch(
        request=_REQUEST,
        bars=(),
        retrieved_at_utc=_NOW,
        completion_evidence=CompletionEvidence.UNAVAILABLE,
        completion_diagnostic=diagnostic,
    )

    assert batch.completion_diagnostic == diagnostic


@pytest.mark.parametrize("diagnostic", [42, True])
def test_batch_rejects_non_text_completion_diagnostic(diagnostic: object) -> None:
    with pytest.raises(TypeError, match="completion_diagnostic must be text"):
        MarketDataBatch(
            request=_REQUEST,
            bars=(),
            retrieved_at_utc=_NOW,
            completion_evidence=CompletionEvidence.UNAVAILABLE,
            completion_diagnostic=diagnostic,  # type: ignore[arg-type]
        )


def test_batch_rejects_blank_completion_diagnostic() -> None:
    with pytest.raises(ValueError, match="completion_diagnostic must not be empty"):
        MarketDataBatch(
            request=_REQUEST,
            bars=(),
            retrieved_at_utc=_NOW,
            completion_evidence=CompletionEvidence.UNAVAILABLE,
            completion_diagnostic="  ",
        )
