from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from metatrader.domain.market_data.terminal_context import (
        InstrumentDescriptor,
        TerminalSnapshot,
    )


class TerminalObservationPort(Protocol):
    """Read-only contract for observing the locally connected MetaTrader terminal."""

    def capture_snapshot(self) -> TerminalSnapshot:
        """Return broker, account-currency, and available-instrument metadata."""

    def inspect_instrument(self, symbol: str) -> InstrumentDescriptor | None:
        """Return exact terminal metadata for a symbol; never guess suffix variants."""
