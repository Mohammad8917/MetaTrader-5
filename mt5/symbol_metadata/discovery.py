"""Symbol discovery through the connected MT5 terminal.

Responsibility: query broker symbol metadata and map it to internal contracts.
Version: v1.00
Python: 3.13.17+
"""
from __future__ import annotations

from core.contracts import SymbolMetadata
from core.errors import MT5OperationError
from mt5.connection.client import MT5Client


class SymbolDiscovery:
    def __init__(self, client: MT5Client) -> None:
        self._client = client

    def discover(self, name: str) -> SymbolMetadata:
        if not name.strip():
            raise ValueError("Symbol name cannot be empty")
        raw = self._client.call("symbol_info", name)
        if raw is None:
            raise MT5OperationError(f"MT5 returned no metadata for symbol {name!r}")
        return SymbolMetadata(
            name=str(getattr(raw, "name", name)),
            digits=int(getattr(raw, "digits")),
            point=float(getattr(raw, "point")),
            trade_tick_size=float(getattr(raw, "trade_tick_size", 0.0) or 0.0),
            trade_contract_size=float(getattr(raw, "trade_contract_size", 0.0) or 0.0),
            currency_base=str(getattr(raw, "currency_base", "") or ""),
            currency_profit=str(getattr(raw, "currency_profit", "") or ""),
            currency_margin=str(getattr(raw, "currency_margin", "") or ""),
        )

    def available_symbols(self) -> tuple[str, ...]:
        records = self._client.call("symbols_get")
        return tuple(sorted(str(record.name) for record in records if getattr(record, "name", None)))
