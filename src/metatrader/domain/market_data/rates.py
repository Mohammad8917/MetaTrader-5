from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum


class MarketTimeframe(StrEnum):
    """Supported native MT5 chart periods, represented without API-specific integers."""

    M1 = "M1"
    M2 = "M2"
    M3 = "M3"
    M4 = "M4"
    M5 = "M5"
    M6 = "M6"
    M10 = "M10"
    M12 = "M12"
    M15 = "M15"
    M20 = "M20"
    M30 = "M30"
    H1 = "H1"
    H2 = "H2"
    H3 = "H3"
    H4 = "H4"
    H6 = "H6"
    H8 = "H8"
    H12 = "H12"
    D1 = "D1"
    W1 = "W1"
    MN1 = "MN1"


class BarCompletion(StrEnum):
    """Completion evidence for a source bar; UNKNOWN is never treated as closed."""

    CLOSED = "closed"
    PROVISIONAL = "provisional"
    UNKNOWN = "unknown"


class CompletionEvidence(StrEnum):
    """Whether the terminal's current-bar marker was successfully identified."""

    IDENTIFIED = "identified"
    UNAVAILABLE = "unavailable"
    MALFORMED = "malformed"


class HistoryCoverage(StrEnum):
    """Evidence about whether the returned history spans the full requested range."""

    UNKNOWN = "unknown"
    COMPLETE = "complete"
    LIMITED = "limited"


def _normalize_utc_datetime(value: datetime, field_name: str) -> datetime:
    if not isinstance(value, datetime):
        raise TypeError(f"{field_name} must be a datetime")
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware")
    return value.astimezone(UTC)


def _require_nonnegative_integer(value: int, field_name: str) -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f"{field_name} must be an integer")
    if value < 0:
        raise ValueError(f"{field_name} must be non-negative")


@dataclass(frozen=True, slots=True)
class MarketDataRequest:
    """Exact-symbol, exact-timeframe history request with an inclusive UTC range."""

    symbol: str
    timeframe: MarketTimeframe
    from_utc: datetime
    to_utc: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.symbol, str):
            raise TypeError("symbol must be text")
        normalized_symbol = self.symbol.strip()
        if not normalized_symbol:
            raise ValueError("symbol must not be empty")
        if not isinstance(self.timeframe, MarketTimeframe):
            raise TypeError("timeframe must be a MarketTimeframe")
        start = _normalize_utc_datetime(self.from_utc, "from_utc")
        end = _normalize_utc_datetime(self.to_utc, "to_utc")
        if start > end:
            raise ValueError("from_utc must not be later than to_utc")
        object.__setattr__(self, "symbol", normalized_symbol)
        object.__setattr__(self, "from_utc", start)
        object.__setattr__(self, "to_utc", end)


@dataclass(frozen=True, slots=True)
class SourceBarObservation:
    """Raw source bar semantics: its timestamp is the UTC bar-open time.

    This is not the analysis OHLCBar, whose timestamp denotes a completed bar's
    close time. Conversion into analysis input requires separately proven close-time
    and completion semantics; this observation alone is never sufficient.
    """

    symbol: str
    timeframe: MarketTimeframe
    open_time_utc: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    tick_volume: int
    spread_points: int
    real_volume: int
    completion: BarCompletion
    retrieved_at_utc: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.symbol, str):
            raise TypeError("symbol must be text")
        normalized_symbol = self.symbol.strip()
        if not normalized_symbol:
            raise ValueError("symbol must not be empty")
        if not isinstance(self.timeframe, MarketTimeframe):
            raise TypeError("timeframe must be a MarketTimeframe")
        if not isinstance(self.completion, BarCompletion):
            raise TypeError("completion must be a BarCompletion")
        open_time = _normalize_utc_datetime(self.open_time_utc, "open_time_utc")
        retrieved_at = _normalize_utc_datetime(self.retrieved_at_utc, "retrieved_at_utc")
        if open_time > retrieved_at:
            raise ValueError("open_time_utc must not be later than retrieved_at_utc")

        for name in ("open", "high", "low", "close"):
            value = getattr(self, name)
            if not isinstance(value, Decimal):
                raise TypeError(f"{name} must be a Decimal")
            if not value.is_finite():
                raise ValueError(f"{name} must be finite")
        if self.low > min(self.open, self.close) or self.high < max(self.open, self.close):
            raise ValueError("OHLC values must satisfy low <= open/close <= high")

        _require_nonnegative_integer(self.tick_volume, "tick_volume")
        _require_nonnegative_integer(self.spread_points, "spread_points")
        _require_nonnegative_integer(self.real_volume, "real_volume")

        object.__setattr__(self, "symbol", normalized_symbol)
        object.__setattr__(self, "open_time_utc", open_time)
        object.__setattr__(self, "retrieved_at_utc", retrieved_at)


@dataclass(frozen=True, slots=True)
class MarketDataBatch:
    """Validated ordered observations and the evidence used to classify bar completion."""

    request: MarketDataRequest
    bars: tuple[SourceBarObservation, ...]
    retrieved_at_utc: datetime
    completion_evidence: CompletionEvidence
    current_bar_open_time_utc: datetime | None = None
    history_coverage: HistoryCoverage = HistoryCoverage.UNKNOWN
    completion_diagnostic: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.request, MarketDataRequest):
            raise TypeError("request must be a MarketDataRequest")
        if not isinstance(self.bars, tuple):
            raise TypeError("bars must be a tuple")
        if not isinstance(self.completion_evidence, CompletionEvidence):
            raise TypeError("completion_evidence must be a CompletionEvidence")
        if not isinstance(self.history_coverage, HistoryCoverage):
            raise TypeError("history_coverage must be a HistoryCoverage")
        if self.completion_diagnostic is not None:
            if not isinstance(self.completion_diagnostic, str):
                raise TypeError("completion_diagnostic must be text when supplied")
            if not self.completion_diagnostic.strip():
                raise ValueError("completion_diagnostic must not be empty")
        retrieved_at = _normalize_utc_datetime(self.retrieved_at_utc, "retrieved_at_utc")

        current_open = self.current_bar_open_time_utc
        if current_open is not None:
            current_open = _normalize_utc_datetime(current_open, "current_bar_open_time_utc")
            if current_open > retrieved_at:
                raise ValueError("current bar open time must not be later than retrieval time")

        if self.completion_evidence is CompletionEvidence.IDENTIFIED:
            if current_open is None:
                raise ValueError("identified completion evidence requires a current bar open time")
        elif current_open is not None:
            raise ValueError("current bar open time requires identified completion evidence")

        previous_open: datetime | None = None
        for bar in self.bars:
            if not isinstance(bar, SourceBarObservation):
                raise TypeError("bars must contain SourceBarObservation values")
            if bar.symbol != self.request.symbol:
                raise ValueError("bar symbol does not match the request")
            if bar.timeframe is not self.request.timeframe:
                raise ValueError("bar timeframe does not match the request")
            if not self.request.from_utc <= bar.open_time_utc <= self.request.to_utc:
                raise ValueError("bar open time is outside the requested range")
            if bar.retrieved_at_utc != retrieved_at:
                raise ValueError("all bars must share the batch retrieval timestamp")
            if previous_open is not None and bar.open_time_utc <= previous_open:
                raise ValueError("bar open times must be strictly increasing")

            if current_open is not None:
                if bar.open_time_utc < current_open:
                    expected_completion = BarCompletion.CLOSED
                elif bar.open_time_utc == current_open:
                    expected_completion = BarCompletion.PROVISIONAL
                else:
                    raise ValueError("bar open time is later than the current bar marker")
            else:
                expected_completion = BarCompletion.UNKNOWN
            if bar.completion is not expected_completion:
                raise ValueError("bar completion conflicts with the batch evidence")
            previous_open = bar.open_time_utc

        object.__setattr__(self, "retrieved_at_utc", retrieved_at)
        object.__setattr__(self, "current_bar_open_time_utc", current_open)

    @property
    def returned_count(self) -> int:
        return len(self.bars)

    @property
    def actual_first_open_time_utc(self) -> datetime | None:
        return self.bars[0].open_time_utc if self.bars else None

    @property
    def actual_last_open_time_utc(self) -> datetime | None:
        return self.bars[-1].open_time_utc if self.bars else None
