# Adapted from ta4j/ta4j FractalDetectionHelper and RecentFractalSwing indicators.
# Upstream source: https://github.com/ta4j/ta4j
# Reviewed at commit f56c651c2c369ca920c844e51321bd7990009ac9.
# SPDX-License-Identifier: MIT. See licenses/MIT-ta4j.txt and the third-party notices.

from __future__ import annotations

import sys
from collections import deque
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

PivotKind = Literal["high", "low"]
_PriceField = Literal["high", "low"]


@dataclass(frozen=True, slots=True)
class OHLCBar:
    """Immutable OHLC values; timestamp is the completed bar's close time."""

    timestamp: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    is_closed: bool

    def __post_init__(self) -> None:
        if not isinstance(self.is_closed, bool):
            raise TypeError("is_closed must be a boolean")
        if not isinstance(self.timestamp, datetime):
            raise TypeError("timestamp must be a datetime")
        if self.timestamp.tzinfo is None or self.timestamp.utcoffset() is None:
            raise ValueError("timestamp must be timezone-aware")
        for name in ("open", "high", "low", "close"):
            value = getattr(self, name)
            if not isinstance(value, Decimal):
                raise TypeError(f"{name} must be a Decimal")
            if not value.is_finite():
                raise ValueError(f"{name} must be finite")
        if self.low > min(self.open, self.close) or self.high < max(self.open, self.close):
            raise ValueError("OHLC values must satisfy low <= open/close <= high")


@dataclass(frozen=True, slots=True)
class ConfirmedPivot:
    kind: PivotKind
    timestamp: datetime
    price: Decimal
    confirmation_timestamp: datetime
    pivot_index: int
    confirmation_index: int

    def __post_init__(self) -> None:
        if self.kind not in ("high", "low"):
            raise ValueError("kind must be 'high' or 'low'")
        for name, value in (
            ("timestamp", self.timestamp),
            ("confirmation_timestamp", self.confirmation_timestamp),
        ):
            if not isinstance(value, datetime):
                raise TypeError(f"{name} must be a datetime")
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError(f"{name} must be timezone-aware")
        if self.timestamp >= self.confirmation_timestamp:
            raise ValueError("pivot timestamp must precede confirmation timestamp")
        if not isinstance(self.price, Decimal) or not self.price.is_finite():
            raise ValueError("price must be a finite Decimal")
        if (
            not isinstance(self.pivot_index, int)
            or isinstance(self.pivot_index, bool)
            or self.pivot_index < 0
        ):
            raise ValueError("pivot_index must be a non-negative integer")
        if (
            not isinstance(self.confirmation_index, int)
            or isinstance(self.confirmation_index, bool)
            or self.confirmation_index <= self.pivot_index
        ):
            raise ValueError("confirmation_index must be an integer after pivot_index")


class ConfirmedPivotDetector:
    """Causal fractal pivots with asymmetric windows and deterministic plateau handling.

    A pivot is emitted only on the completed bar that supplies the final required
    right-side observation. Equal-price plateaus are represented by their earlier
    midpoint when the plateau length is permitted; oversized plateaus are rejected.
    """

    __slots__ = (
        "_allowed_equal_bars",
        "_bars_seen",
        "_following_bars",
        "_last_timestamp",
        "_preceding_bars",
        "_window",
    )

    def __init__(
        self,
        preceding_bars: int,
        following_bars: int | None = None,
        *,
        allowed_equal_bars: int = 0,
    ) -> None:
        if (
            not isinstance(preceding_bars, int)
            or isinstance(preceding_bars, bool)
            or preceding_bars < 1
        ):
            raise ValueError("preceding_bars must be a positive integer")
        resolved_following = preceding_bars if following_bars is None else following_bars
        if (
            not isinstance(resolved_following, int)
            or isinstance(resolved_following, bool)
            or resolved_following < 1
        ):
            raise ValueError("following_bars must be a positive integer")
        if (
            not isinstance(allowed_equal_bars, int)
            or isinstance(allowed_equal_bars, bool)
            or allowed_equal_bars < 0
        ):
            raise ValueError("allowed_equal_bars must be a non-negative integer")

        window_size = preceding_bars + resolved_following + allowed_equal_bars + 1
        if window_size > sys.maxsize:
            raise ValueError("combined confirmation window exceeds the platform limit")

        self._preceding_bars = preceding_bars
        self._following_bars = resolved_following
        self._allowed_equal_bars = allowed_equal_bars
        self._window: deque[tuple[int, OHLCBar]] = deque(maxlen=window_size)
        self._bars_seen = 0
        self._last_timestamp: datetime | None = None

    @property
    def bars_seen(self) -> int:
        return self._bars_seen

    @property
    def confirmation_lag(self) -> int:
        """Minimum number of completed bars required after a plateau ends."""
        return self._following_bars

    @property
    def preceding_bars(self) -> int:
        return self._preceding_bars

    @property
    def following_bars(self) -> int:
        return self._following_bars

    @property
    def allowed_equal_bars(self) -> int:
        return self._allowed_equal_bars

    def update(self, bar: OHLCBar) -> tuple[ConfirmedPivot, ...]:
        if not isinstance(bar, OHLCBar):
            raise TypeError("bar must be a validated OHLCBar")
        if not bar.is_closed:
            raise ValueError("only completed bars can confirm pivots")
        if self._last_timestamp is not None and bar.timestamp <= self._last_timestamp:
            raise ValueError("bar timestamps must be strictly increasing")

        index = self._bars_seen
        self._window.append((index, bar))
        self._bars_seen += 1
        self._last_timestamp = bar.timestamp
        minimum_window = self._preceding_bars + self._following_bars + 1
        if len(self._window) < minimum_window:
            return ()

        window = tuple(self._window)
        found: list[ConfirmedPivot] = []
        high = self._find_confirmed_pivot(window, "high", "high")
        low = self._find_confirmed_pivot(window, "low", "low")
        if high is not None:
            found.append(high)
        if low is not None:
            found.append(low)
        return tuple(found)

    def _find_confirmed_pivot(
        self,
        window: tuple[tuple[int, OHLCBar], ...],
        kind: PivotKind,
        field: _PriceField,
    ) -> ConfirmedPivot | None:
        plateau_end = len(window) - 1 - self._following_bars
        pivot_price = getattr(window[plateau_end][1], field)
        plateau_start = plateau_end
        for _ in range(self._allowed_equal_bars):
            if plateau_start == 0:
                break
            previous_price = getattr(window[plateau_start - 1][1], field)
            if previous_price != pivot_price:
                break
            plateau_start -= 1
        if plateau_start < self._preceding_bars:
            return None
        if getattr(window[plateau_start - 1][1], field) == pivot_price:
            return None

        plateau_length = plateau_end - plateau_start + 1
        is_high = kind == "high"
        for offset in range(plateau_start - self._preceding_bars, plateau_start):
            comparison = getattr(window[offset][1], field)
            if (is_high and comparison >= pivot_price) or (
                not is_high and comparison <= pivot_price
            ):
                return None

        for offset in range(plateau_end + 1, len(window)):
            comparison = getattr(window[offset][1], field)
            if (is_high and comparison >= pivot_price) or (
                not is_high and comparison <= pivot_price
            ):
                return None

        canonical_offset = plateau_start + (plateau_length - 1) // 2
        pivot_index, pivot_bar = window[canonical_offset]
        confirmation_index, confirmation_bar = window[-1]
        return ConfirmedPivot(
            kind=kind,
            timestamp=pivot_bar.timestamp,
            price=pivot_price,
            confirmation_timestamp=confirmation_bar.timestamp,
            pivot_index=pivot_index,
            confirmation_index=confirmation_index,
        )

    def reset(self) -> None:
        self._window.clear()
        self._bars_seen = 0
        self._last_timestamp = None
