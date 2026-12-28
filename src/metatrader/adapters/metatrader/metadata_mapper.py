from __future__ import annotations

from collections.abc import Mapping, Sequence
from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime

from metatrader.domain.market_data.terminal_context import (
    BrokerIdentity,
    InstrumentDescriptor,
    TerminalContext,
    TerminalSnapshot,
)


class TerminalMetadataMappingError(ValueError):
    """Raised when terminal-reported metadata cannot be mapped without guessing."""


def _required_text(data: Mapping[str, object], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise TerminalMetadataMappingError(f"Required terminal field {key!r} is missing")
    return value.strip()


def _required_version(value: object) -> str:
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise TerminalMetadataMappingError("Terminal build/version is missing or invalid")
    version = str(value).strip()
    if not version:
        raise TerminalMetadataMappingError("Terminal build/version is missing or invalid")
    return version


def _optional_text(data: Mapping[str, object], key: str) -> str | None:
    value = data.get(key)
    if value is None:
        return None
    if not isinstance(value, str):
        raise TerminalMetadataMappingError(f"Optional terminal field {key!r} must be text")
    normalized = value.strip()
    return normalized or None


def _optional_integer(data: Mapping[str, object], key: str) -> int | None:
    value = data.get(key)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise TerminalMetadataMappingError(f"Optional terminal field {key!r} must be an integer")
    return value


def _optional_decimal(data: Mapping[str, object], key: str) -> Decimal | None:
    value = data.get(key)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise TerminalMetadataMappingError(f"Optional terminal field {key!r} must be numeric")
    try:
        normalized = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise TerminalMetadataMappingError(
            f"Optional terminal field {key!r} is not a valid decimal"
        ) from None
    if not normalized.is_finite():
        raise TerminalMetadataMappingError(f"Optional terminal field {key!r} must be finite")
    if normalized < 0:
        raise TerminalMetadataMappingError(f"Optional terminal field {key!r} cannot be negative")
    return normalized if normalized > 0 else None


def _connection_state(data: Mapping[str, object]) -> bool | None:
    value = data.get("connected")
    if value is None:
        return None
    if not isinstance(value, bool):
        raise TerminalMetadataMappingError("Terminal connection state must be boolean or unknown")
    return value


def _map_instrument(data: Mapping[str, object]) -> InstrumentDescriptor:
    if not isinstance(data, Mapping):
        raise TerminalMetadataMappingError("Instrument metadata row must be a mapping")
    return InstrumentDescriptor(
        symbol=_required_text(data, "name"),
        description=_optional_text(data, "description") or "",
        base_currency=_optional_text(data, "currency_base"),
        quote_currency=None,
        profit_currency=_optional_text(data, "currency_profit"),
        margin_currency=_optional_text(data, "currency_margin"),
        digits=_optional_integer(data, "digits"),
        point=_optional_decimal(data, "point"),
        tick_size=_optional_decimal(data, "trade_tick_size"),
        contract_size=_optional_decimal(data, "trade_contract_size"),
        path=_optional_text(data, "path"),
    )


def map_terminal_snapshot(
    terminal_info: Mapping[str, object],
    account_info: Mapping[str, object] | None,
    symbols: Sequence[Mapping[str, object]] | None,
    observed_at: datetime,
) -> TerminalSnapshot:
    """Map allowlisted local MT5 metadata; never infer quote currency or retain credentials."""
    product = _required_text(terminal_info, "name")
    version = _required_version(terminal_info.get("build"))
    connected = _connection_state(terminal_info)

    broker: BrokerIdentity | None = None
    account_currency: str | None = None
    instruments: tuple[InstrumentDescriptor, ...] = ()

    if connected is True:
        if account_info is not None:
            company = _optional_text(account_info, "company")
            server = _optional_text(account_info, "server")
            if company is not None and server is not None:
                broker = BrokerIdentity(company=company, server=server)
            account_currency = _optional_text(account_info, "currency")
        if symbols is None:
            raise TerminalMetadataMappingError("Connected terminal symbol catalogue is unavailable")
        instruments = tuple(_map_instrument(symbol) for symbol in symbols)

    context = TerminalContext(
        product=product,
        version=version,
        broker=broker,
        account_currency=account_currency,
        connected=connected,
        observed_at=observed_at,
    )
    return TerminalSnapshot(context=context, instruments=instruments)
