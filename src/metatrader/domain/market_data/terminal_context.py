from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime

_CURRENCY_CODE = re.compile(r"[A-Z0-9]{3,12}\Z")


def _normalize_currency(value: str | None, field_name: str) -> str | None:
    if value is None:
        return None
    normalized = value.strip().upper()
    if not normalized:
        return None
    if _CURRENCY_CODE.fullmatch(normalized) is None:
        raise ValueError(f"{field_name} must be a 3-to-12 character alphanumeric code")
    return normalized


def _require_positive_decimal(value: Decimal | None, field_name: str) -> None:
    if value is not None and (
        not isinstance(value, Decimal) or not value.is_finite() or value <= 0
    ):
        raise ValueError(f"{field_name} must be a finite positive Decimal when available")


def _require_aware_datetime(value: datetime, field_name: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware")


@dataclass(frozen=True, slots=True)
class BrokerIdentity:
    company: str
    server: str

    def __post_init__(self) -> None:
        company = self.company.strip()
        server = self.server.strip()
        if not company:
            raise ValueError("Broker company must not be empty")
        if not server:
            raise ValueError("Broker server must not be empty")
        object.__setattr__(self, "company", company)
        object.__setattr__(self, "server", server)


@dataclass(frozen=True, slots=True)
class TerminalContext:
    product: str
    version: str
    broker: BrokerIdentity | None
    account_currency: str | None
    connected: bool | None
    observed_at: datetime

    def __post_init__(self) -> None:
        if not self.product.strip():
            raise ValueError("Terminal product must not be empty")
        if not self.version.strip():
            raise ValueError("Terminal version must not be empty")
        _require_aware_datetime(self.observed_at, "observed_at")
        object.__setattr__(
            self,
            "account_currency",
            _normalize_currency(self.account_currency, "account_currency"),
        )
        if self.connected is not None and not isinstance(self.connected, bool):
            raise ValueError("connected must be true, false, or unknown")
        if self.connected is not True and (
            self.broker is not None or self.account_currency is not None
        ):
            raise ValueError(
                "A disconnected or unknown terminal cannot claim account identity or currency"
            )


@dataclass(frozen=True, slots=True)
class InstrumentDescriptor:
    symbol: str
    description: str
    base_currency: str | None
    quote_currency: str | None
    profit_currency: str | None
    margin_currency: str | None
    digits: int | None
    point: Decimal | None
    tick_size: Decimal | None
    contract_size: Decimal | None
    path: str | None = None

    def __post_init__(self) -> None:
        symbol = self.symbol.strip()
        if not symbol:
            raise ValueError("Instrument symbol must not be empty")
        if self.digits is not None and (
            not isinstance(self.digits, int)
            or isinstance(self.digits, bool)
            or not 0 <= self.digits <= 12
        ):
            raise ValueError("Instrument digits must be between 0 and 12 when available")
        for field_name in ("point", "tick_size", "contract_size"):
            _require_positive_decimal(getattr(self, field_name), field_name)
        object.__setattr__(self, "symbol", symbol)
        for field_name in ("base_currency", "quote_currency", "profit_currency", "margin_currency"):
            object.__setattr__(
                self,
                field_name,
                _normalize_currency(getattr(self, field_name), field_name),
            )
        if self.path is not None:
            normalized_path = self.path.strip()
            object.__setattr__(self, "path", normalized_path or None)


@dataclass(frozen=True, slots=True)
class TerminalSnapshot:
    context: TerminalContext
    instruments: tuple[InstrumentDescriptor, ...]

    def __post_init__(self) -> None:
        if self.context.connected is not True and self.instruments:
            raise ValueError(
                "A disconnected or unknown terminal cannot claim an available instrument list"
            )
        normalized_symbols = [item.symbol.casefold() for item in self.instruments]
        if len(normalized_symbols) != len(set(normalized_symbols)):
            raise ValueError("Instrument symbols must be unique within a terminal snapshot")
