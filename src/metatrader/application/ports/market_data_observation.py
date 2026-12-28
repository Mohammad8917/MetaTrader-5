from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from metatrader.domain.market_data.rates import MarketDataBatch, MarketDataRequest


class MarketDataObservationPort(Protocol):
    """Read-only contract for retrieving source-preserving MT5 bar observations."""

    def observe_bars(self, request: MarketDataRequest) -> MarketDataBatch:
        """Return ordered source bars without guessing completion or close times."""
