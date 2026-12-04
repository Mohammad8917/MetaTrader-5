"""Immutable data contracts shared across application layers.

Responsibility: define canonical, validated market-data value objects only.
Version: v1.00
Python: 3.13.17+
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from math import isfinite


@dataclass(frozen=True, slots=True)
class Candle:
    """One OHLCV bar with a UTC-aware opening timestamp."""

    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    tick_volume: int = 0
    spread: int = 0
    real_volume: int = 0

    def __post_init__(self) -> None:
        if self.timestamp.tzinfo is None:
            raise ValueError("Candle timestamp must be timezone-aware")
        object.__setattr__(self, "timestamp", self.timestamp.astimezone(timezone.utc))
        prices = (self.open, self.high, self.low, self.close)
        if not all(isfinite(value) for value in prices):
            raise ValueError("Candle prices must be finite")
        if self.high < max(self.open, self.close, self.low):
            raise ValueError("Candle high is inconsistent with OHLC values")
        if self.low > min(self.open, self.close, self.high):
            raise ValueError("Candle low is inconsistent with OHLC values")
        if min(self.tick_volume, self.spread, self.real_volume) < 0:
            raise ValueError("Candle volume and spread fields cannot be negative")


@dataclass(frozen=True, slots=True)
class Tick:
    """One market tick normalized to UTC."""

    timestamp: datetime
    bid: float
    ask: float
    last: float = 0.0
    volume: float = 0.0

    def __post_init__(self) -> None:
        if self.timestamp.tzinfo is None:
            raise ValueError("Tick timestamp must be timezone-aware")
        object.__setattr__(self, "timestamp", self.timestamp.astimezone(timezone.utc))
        if not all(isfinite(value) for value in (self.bid, self.ask, self.last, self.volume)):
            raise ValueError("Tick values must be finite")
        if self.bid < 0 or self.ask < 0 or self.volume < 0:
            raise ValueError("Bid, ask, and volume cannot be negative")
        if self.ask and self.bid and self.ask < self.bid:
            raise ValueError("Ask cannot be lower than bid")


@dataclass(frozen=True, slots=True)
class SymbolMetadata:
    """Broker-provided metadata for one tradable symbol."""

    name: str
    digits: int
    point: float
    trade_tick_size: float = 0.0
    trade_contract_size: float = 0.0
    currency_base: str = ""
    currency_profit: str = ""
    currency_margin: str = ""

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Symbol name cannot be empty")
        if self.digits < 0 or self.point <= 0:
            raise ValueError("Symbol digits and point are invalid")
        if not isfinite(self.point):
            raise ValueError("Symbol point must be finite")
