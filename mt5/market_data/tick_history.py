"""Historical tick retrieval orchestration for the connected MT5 terminal.

Responsibility: validate tick-history requests, dispatch the matching MT5 tick
operation, and delegate raw-record conversion to its existing owner.
Version: v1.00
Python: 3.13.17+
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import IntEnum
from typing import Literal

from core.contracts import Tick
from mt5.connection.client import MT5Client
from mt5.market_data.ticks import ticks_from_mt5
from mt5.market_data.timeutil import to_utc


class TickCopyFlag(IntEnum):
    """Supported official MT5 copy-tick flag values."""

    ALL = 0
    INFO = 1
    TRADE = 2


_SUPPORTED_FLAGS = frozenset(flag.value for flag in TickCopyFlag)


@dataclass(frozen=True, slots=True)
class TickHistoryRequest:
    """One explicit MT5 tick-history request in from or range mode."""

    symbol: str
    mode: Literal["from", "range"]
    start: datetime
    flags: int | TickCopyFlag
    count: int | None = None
    end: datetime | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.symbol, str) or not self.symbol.strip():
            raise ValueError("symbol must be a non-empty string")
        if self.mode not in ("from", "range"):
            raise ValueError("mode must be 'from' or 'range'")
        start = _required_utc(self.start, "start")
        object.__setattr__(self, "start", start)

        if isinstance(self.flags, bool) or not isinstance(self.flags, int):
            raise ValueError("flags must be one supported MT5 tick-copy flag")
        if int(self.flags) not in _SUPPORTED_FLAGS:
            raise ValueError("flags must be one supported MT5 tick-copy flag")
        object.__setattr__(self, "flags", int(self.flags))

        if self.mode == "from":
            if isinstance(self.count, bool) or not isinstance(self.count, int) or self.count <= 0:
                raise ValueError("count must be a positive integer")
            if self.end is not None:
                raise ValueError("from mode does not accept end")
        else:
            if self.count is not None:
                raise ValueError("range mode does not accept count")
            end = _required_utc(self.end, "end")
            if end <= start:
                raise ValueError("end must be later than start")
            object.__setattr__(self, "end", end)


def _required_utc(value: datetime | None, field_name: str) -> datetime:
    if value is None:
        raise ValueError(f"{field_name} is required")
    try:
        return to_utc(value)
    except ValueError as exc:
        raise ValueError(f"{field_name} must be a timezone-aware datetime") from exc


class TickHistoryService:
    """Retrieve canonical ticks through an injected, connected MT5 client."""

    def __init__(self, client: MT5Client) -> None:
        if not callable(getattr(client, "call", None)):
            raise TypeError("client must provide a callable call() method")
        self._client = client

    def fetch_ticks(self, request: TickHistoryRequest) -> tuple[Tick, ...]:
        """Fetch ticks without reordering, filtering, or synthesizing records."""
        if not isinstance(request, TickHistoryRequest):
            raise TypeError("request must be a TickHistoryRequest")

        if request.mode == "from":
            raw = self._client.call(
                "copy_ticks_from", request.symbol, request.start, request.count, request.flags
            )
        else:
            raw = self._client.call(
                "copy_ticks_range", request.symbol, request.start, request.end, request.flags
            )
        return ticks_from_mt5(raw)
