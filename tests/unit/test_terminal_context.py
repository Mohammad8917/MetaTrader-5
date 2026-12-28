from dataclasses import fields
from datetime import UTC, datetime, timedelta, tzinfo
from decimal import Decimal

import pytest

from metatrader.domain.market_data.terminal_context import (
    BrokerIdentity,
    InstrumentDescriptor,
    TerminalContext,
    TerminalSnapshot,
)


def _context(*, connected: bool | None = True) -> TerminalContext:
    broker = (
        BrokerIdentity(company=" Example Broker ", server=" Demo-Server ")
        if connected is True
        else None
    )
    return TerminalContext(
        product="MetaTrader 5",
        version="5000",
        broker=broker,
        account_currency=" eur " if connected is True else None,
        connected=connected,
        observed_at=datetime(2026, 12, 27, tzinfo=UTC),
    )


def _instrument(symbol: str = "EURUSD.a") -> InstrumentDescriptor:
    return InstrumentDescriptor(
        symbol=symbol,
        description="Euro vs US Dollar",
        base_currency="eur",
        quote_currency="usd",
        profit_currency="usd",
        margin_currency="eur",
        digits=5,
        point=Decimal("0.00001"),
        tick_size=Decimal("0.00001"),
        contract_size=Decimal("100000"),
        path="Forex\\Majors",
    )


def test_broker_identity_trims_but_does_not_infer_values() -> None:
    broker = BrokerIdentity(company=" Broker Ltd ", server="Broker-Live-2")
    assert broker.company == "Broker Ltd"
    assert broker.server == "Broker-Live-2"


def test_terminal_context_normalizes_account_currency() -> None:
    assert _context().account_currency == "EUR"


def test_connected_terminal_can_represent_unknown_broker_identity() -> None:
    context = TerminalContext(
        product="MetaTrader 5",
        version="5000",
        broker=None,
        account_currency=None,
        connected=True,
        observed_at=datetime(2026, 12, 27, tzinfo=UTC),
    )
    assert context.connected is True
    assert context.broker is None


def test_terminal_context_rejects_naive_observation_timestamp() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        TerminalContext(
            product="MetaTrader 5",
            version="5000",
            broker=None,
            account_currency=None,
            connected=False,
            observed_at=datetime(2026, 12, 27),
        )


def test_instrument_preserves_exact_broker_symbol_and_normalizes_currencies() -> None:
    instrument = _instrument()
    assert instrument.symbol == "EURUSD.a"
    assert instrument.base_currency == "EUR"
    assert instrument.quote_currency == "USD"
    assert instrument.profit_currency == "USD"
    assert instrument.margin_currency == "EUR"


def test_non_fx_instrument_can_have_no_currency_pair_metadata() -> None:
    instrument = InstrumentDescriptor(
        symbol="US500.cash",
        description="US 500 cash index",
        base_currency=None,
        quote_currency=None,
        profit_currency="USD",
        margin_currency="USD",
        digits=1,
        point=Decimal("0.1"),
        tick_size=Decimal("0.1"),
        contract_size=Decimal("1"),
    )
    assert instrument.base_currency is None


def test_instrument_rejects_non_positive_tick_size() -> None:
    with pytest.raises(ValueError, match="tick_size"):
        InstrumentDescriptor(
            symbol="EURUSD",
            description="",
            base_currency="EUR",
            quote_currency="USD",
            profit_currency="USD",
            margin_currency="USD",
            digits=5,
            point=Decimal("0.00001"),
            tick_size=Decimal("0"),
            contract_size=Decimal("100000"),
        )


def test_snapshot_rejects_duplicate_symbols_case_insensitively() -> None:
    with pytest.raises(ValueError, match="unique"):
        TerminalSnapshot(
            context=_context(),
            instruments=(_instrument("EURUSD"), _instrument("eurusd")),
        )


def test_disconnected_terminal_cannot_claim_available_instruments() -> None:
    with pytest.raises(ValueError, match="disconnected or unknown terminal"):
        TerminalSnapshot(context=_context(connected=False), instruments=(_instrument(),))


def test_unknown_connection_state_cannot_claim_account_metadata() -> None:
    with pytest.raises(ValueError, match="cannot claim account identity or currency"):
        TerminalContext(
            product="MetaTrader 5",
            version="5000",
            broker=None,
            account_currency="EUR",
            connected=None,
            observed_at=datetime(2026, 12, 27, tzinfo=UTC),
        )


def test_unknown_connection_state_is_preserved_without_account_metadata() -> None:
    context = _context(connected=None)
    assert context.connected is None
    assert context.broker is None
    assert context.account_currency is None
    assert TerminalSnapshot(context=context, instruments=()).instruments == ()


def test_disconnected_terminal_cannot_claim_account_currency() -> None:
    with pytest.raises(ValueError, match="cannot claim account identity or currency"):
        TerminalContext(
            product="MetaTrader 5",
            version="5000",
            broker=None,
            account_currency="EUR",
            connected=False,
            observed_at=datetime(2026, 12, 27, tzinfo=UTC),
        )


def test_terminal_context_rejects_non_boolean_connection_state() -> None:
    with pytest.raises(ValueError, match="connected must be"):
        TerminalContext(
            product="MetaTrader 5",
            version="5000",
            broker=None,
            account_currency=None,
            connected=1,  # type: ignore[arg-type]
            observed_at=datetime(2026, 12, 27, tzinfo=UTC),
        )


def test_currency_fields_reject_ambiguous_non_codes() -> None:
    with pytest.raises(ValueError, match="account_currency"):
        TerminalContext(
            product="MetaTrader 5",
            version="5000",
            broker=None,
            account_currency="EURO/USD",
            connected=True,
            observed_at=datetime(2026, 12, 27, tzinfo=UTC),
        )


def test_terminal_context_does_not_store_account_credentials() -> None:
    field_names = {item.name for item in fields(TerminalContext)}
    assert field_names.isdisjoint(
        {"login", "account_id", "password", "investor_password", "authentication_token"}
    )


class _NoOffsetTimezone(tzinfo):
    def utcoffset(self, dt: datetime | None) -> timedelta | None:
        del dt
        return None

    def dst(self, dt: datetime | None) -> timedelta | None:
        del dt
        return None

    def tzname(self, dt: datetime | None) -> str | None:
        del dt
        return "no-offset"


def test_empty_currency_normalizes_to_unknown() -> None:
    assert _context().account_currency == "EUR"
    context = TerminalContext(
        product="MetaTrader 5",
        version="5000",
        broker=None,
        account_currency="   ",
        connected=False,
        observed_at=datetime(2026, 12, 27, tzinfo=UTC),
    )
    assert context.account_currency is None


@pytest.mark.parametrize(
    ("company", "server"),
    [("", "Demo"), ("Broker", "")],
)
def test_broker_identity_rejects_missing_company_or_server(company: str, server: str) -> None:
    with pytest.raises(ValueError):
        BrokerIdentity(company=company, server=server)


@pytest.mark.parametrize(
    ("product", "version"),
    [("", "5000"), ("MetaTrader 5", "")],
)
def test_terminal_context_rejects_missing_product_or_version(product: str, version: str) -> None:
    with pytest.raises(ValueError):
        TerminalContext(
            product=product,
            version=version,
            broker=None,
            account_currency=None,
            connected=False,
            observed_at=datetime(2026, 12, 27, tzinfo=UTC),
        )


def test_terminal_context_rejects_timezone_without_utc_offset() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        TerminalContext(
            product="MetaTrader 5",
            version="5000",
            broker=None,
            account_currency=None,
            connected=False,
            observed_at=datetime(2026, 12, 27, tzinfo=_NoOffsetTimezone()),
        )


def test_instrument_rejects_non_decimal_precision_fields() -> None:
    with pytest.raises(ValueError, match="point"):
        InstrumentDescriptor(
            symbol="EURUSD",
            description="",
            base_currency="EUR",
            quote_currency="USD",
            profit_currency="USD",
            margin_currency="USD",
            digits=5,
            point=1.0,  # type: ignore[arg-type]
            tick_size=Decimal("0.00001"),
            contract_size=Decimal("100000"),
        )


def test_instrument_rejects_non_finite_precision_fields() -> None:
    with pytest.raises(ValueError, match="tick_size"):
        InstrumentDescriptor(
            symbol="EURUSD",
            description="",
            base_currency="EUR",
            quote_currency="USD",
            profit_currency="USD",
            margin_currency="USD",
            digits=5,
            point=Decimal("0.00001"),
            tick_size=Decimal("NaN"),
            contract_size=Decimal("100000"),
        )


@pytest.mark.parametrize("digits", [-1, 13, True])
def test_instrument_rejects_invalid_digits(digits: int | bool) -> None:
    with pytest.raises(ValueError, match="digits"):
        InstrumentDescriptor(
            symbol="EURUSD",
            description="",
            base_currency="EUR",
            quote_currency="USD",
            profit_currency="USD",
            margin_currency="USD",
            digits=digits,  # type: ignore[arg-type]
            point=Decimal("0.00001"),
            tick_size=Decimal("0.00001"),
            contract_size=Decimal("100000"),
        )


def test_instrument_rejects_empty_symbol() -> None:
    with pytest.raises(ValueError, match="symbol"):
        InstrumentDescriptor(
            symbol="   ",
            description="",
            base_currency=None,
            quote_currency=None,
            profit_currency=None,
            margin_currency=None,
            digits=None,
            point=None,
            tick_size=None,
            contract_size=None,
        )


def test_instrument_preserves_unknown_precision_as_unknown() -> None:
    instrument = InstrumentDescriptor(
        symbol="CUSTOM",
        description="",
        base_currency=None,
        quote_currency=None,
        profit_currency=None,
        margin_currency=None,
        digits=None,
        point=None,
        tick_size=None,
        contract_size=None,
    )
    assert instrument.digits is None
    assert instrument.point is None
    assert instrument.tick_size is None
    assert instrument.contract_size is None


def test_empty_instrument_path_normalizes_to_none() -> None:
    assert _instrument().path == "Forex\\Majors"
    instrument = InstrumentDescriptor(
        symbol="US500.cash",
        description="",
        base_currency=None,
        quote_currency=None,
        profit_currency="USD",
        margin_currency="USD",
        digits=1,
        point=Decimal("0.1"),
        tick_size=Decimal("0.1"),
        contract_size=Decimal("1"),
        path="   ",
    )
    assert instrument.path is None


def test_snapshot_accepts_unique_instruments() -> None:
    snapshot = TerminalSnapshot(
        context=_context(),
        instruments=(_instrument("EURUSD"), _instrument("GBPUSD")),
    )
    assert len(snapshot.instruments) == 2
