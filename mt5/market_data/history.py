"""Historical candle retrieval orchestration for the connected MT5 terminal.

Responsibility: validate candle-history requests, dispatch the matching MT5 rates
operation, and delegate conversion and sequence validation to their owners.
Version: v1.00
Python: 3.13.17+
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from core.contracts import Candle
from mt5.connection.client import MT5Client
from mt5.market_data.candles import candles_from_mt5
from mt5.market_data.timeframes import Timeframe, normalize_timeframe
from mt5.market_data.timeutil import to_utc
from mt5.market_data.validator import validate_candles


# Values are the fixed timeframe identifiers defined by the official MT5 Python API.
# Keep this API-boundary translation here; Timeframe remains the project's name contract.
_MT5_TIMEFRAME_VALUES: dict[Timeframe, int] = {
    Timeframe.M1: 1,
    Timeframe.M2: 2,
    Timeframe.M3: 3,
    Timeframe.M4: 4,
    Timeframe.M5: 5,
    Timeframe.M6: 6,
    Timeframe.M10: 10,
    Timeframe.M12: 12,
    Timeframe.M15: 15,
    Timeframe.M20: 20,
    Timeframe.M30: 30,
    Timeframe.H1: 16_385,
    Timeframe.H2: 16_386,
    Timeframe.H3: 16_387,
    Timeframe.H4: 16_388,
    Timeframe.H6: 16_390,
    Timeframe.H8: 16_392,
    Timeframe.H12: 16_396,
    Timeframe.D1: 16_408,
    Timeframe.W1: 32_769,
    Timeframe.MN1: 49_153,
}


@dataclass(frozen=True, slots=True)
class CandleHistoryRequest:
    """One explicit MT5 candle-history request.

    Modes:
      * from: requires start and positive count.
      * from_pos: requires non-negative start_pos and positive count.
      * range: requires start and end, with end later than start.
    """

    symbol: str
    timeframe: str | Timeframe
    mode: Literal["from", "from_pos", "range"]
    start: datetime | None = None
    count: int | None = None
    start_pos: int | None = None
    end: datetime | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.symbol, str) or not self.symbol.strip():
            raise ValueError("symbol must be a non-empty string")
        if self.mode not in ("from", "from_pos", "range"):
            raise ValueError("mode must be 'from', 'from_pos', or 'range'")

        try:
            timeframe = normalize_timeframe(self.timeframe)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid timeframe: {self.timeframe!r}") from exc
        object.__setattr__(self, "timeframe", timeframe)

        if self.mode == "from":
            _validate_count(self.count)
            if self.start_pos is not None or self.end is not None:
                raise ValueError("from mode accepts only start and count")
            object.__setattr__(self, "start", _required_utc(self.start, "start"))
        elif self.mode == "from_pos":
            _validate_count(self.count)
            if (
                isinstance(self.start_pos, bool)
                or not isinstance(self.start_pos, int)
                or self.start_pos < 0
            ):
                raise ValueError("start_pos must be a non-negative integer")
            if self.start is not None or self.end is not None:
                raise ValueError("from_pos mode accepts only start_pos and count")
        else:
            if self.count is not None or self.start_pos is not None:
                raise ValueError("range mode accepts only start and end")
            start = _required_utc(self.start, "start")
            end = _required_utc(self.end, "end")
            if end <= start:
                raise ValueError("end must be later than start")
            object.__setattr__(self, "start", start)
            object.__setattr__(self, "end", end)


def _validate_count(value: int | None) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError("count must be a positive integer")


def _required_utc(value: datetime | None, field_name: str) -> datetime:
    if value is None:
        raise ValueError(f"{field_name} is required")
    try:
        return to_utc(value)
    except ValueError as exc:
        raise ValueError(f"{field_name} must be a timezone-aware datetime") from exc


class HistoryService:
    """Retrieve canonical candles through an injected, connected MT5 client."""

    def __init__(self, client: MT5Client) -> None:
        if not callable(getattr(client, "call", None)):
            raise TypeError("client must provide a callable call() method")
        self._client = client

    def fetch_candles(self, request: CandleHistoryRequest) -> tuple[Candle, ...]:
        """Fetch candles using exactly the operation selected by request.mode."""
        if not isinstance(request, CandleHistoryRequest):
            raise TypeError("request must be a CandleHistoryRequest")

        timeframe = _MT5_TIMEFRAME_VALUES[request.timeframe]
        if request.mode == "from":
            raw = self._client.call(
                "copy_rates_from", request.symbol, timeframe, request.start, request.count
            )
        elif request.mode == "from_pos":
            raw = self._client.call(
                "copy_rates_from_pos",
                request.symbol,
                timeframe,
                request.start_pos,
                request.count,
            )
        else:
            raw = self._client.call(
                "copy_rates_range", request.symbol, timeframe, request.start, request.end
            )

        candles = candles_from_mt5(raw)
        if candles:
            validate_candles(candles)
        return candles
