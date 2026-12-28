from datetime import UTC, datetime
from decimal import Decimal

import pytest

from metatrader.adapters.metatrader.metadata_mapper import (
    TerminalMetadataMappingError,
    map_terminal_snapshot,
)
from metatrader.domain.market_data.terminal_context import BrokerIdentity


def _terminal_info(*, connected: bool | None = True) -> dict[str, object]:
    return {"name": "MetaTrader 5", "build": 5410, "connected": connected}


def _account_info() -> dict[str, object]:
    return {
        "company": " Example Broker ",
        "server": " Demo-Server ",
        "currency": " eur ",
        "login": 123456,
        "password": "must-not-be-copied",
        "balance": 10000.0,
    }


def _symbol(**overrides: object) -> dict[str, object]:
    data: dict[str, object] = {
        "name": "EURUSD.a",
        "description": "Euro vs US Dollar",
        "currency_base": "EUR",
        "currency_profit": "USD",
        "currency_margin": "EUR",
        "digits": 5,
        "point": 0.00001,
        "trade_tick_size": 0.00001,
        "trade_contract_size": 100000.0,
        "path": "Forex\\Majors",
    }
    data.update(overrides)
    return data


def test_mapper_preserves_exact_terminal_account_and_symbol_metadata() -> None:
    snapshot = map_terminal_snapshot(
        _terminal_info(),
        _account_info(),
        (_symbol(),),
        datetime(2026, 12, 27, tzinfo=UTC),
    )
    assert snapshot.context.product == "MetaTrader 5"
    assert snapshot.context.version == "5410"
    assert snapshot.context.connected is True
    assert snapshot.context.broker == BrokerIdentity("Example Broker", "Demo-Server")
    assert snapshot.context.account_currency == "EUR"
    instrument = snapshot.instruments[0]
    assert instrument.symbol == "EURUSD.a"
    assert instrument.base_currency == "EUR"
    assert instrument.profit_currency == "USD"
    assert instrument.margin_currency == "EUR"
    assert instrument.quote_currency is None
    assert instrument.point == Decimal("0.00001")
    assert instrument.tick_size == Decimal("0.00001")
    assert instrument.contract_size == Decimal("100000.0")
    assert instrument.path == "Forex\\Majors"


def test_mapper_does_not_copy_account_identifiers_or_credentials() -> None:
    snapshot = map_terminal_snapshot(
        _terminal_info(),
        _account_info(),
        (),
        datetime(2026, 12, 27, tzinfo=UTC),
    )
    assert "login" not in repr(snapshot)
    assert "password" not in repr(snapshot)
    assert "balance" not in repr(snapshot)


@pytest.mark.parametrize("connection", [False, None])
def test_mapper_discards_account_and_symbol_data_when_not_connected(
    connection: bool | None,
) -> None:
    snapshot = map_terminal_snapshot(
        _terminal_info(connected=connection),
        _account_info(),
        (_symbol(),),
        datetime(2026, 12, 27, tzinfo=UTC),
    )
    assert snapshot.context.connected is connection
    assert snapshot.context.broker is None
    assert snapshot.context.account_currency is None
    assert snapshot.instruments == ()


def test_mapper_allows_connected_terminal_with_missing_account_information() -> None:
    snapshot = map_terminal_snapshot(
        _terminal_info(),
        None,
        (),
        datetime(2026, 12, 27, tzinfo=UTC),
    )
    assert snapshot.context.connected is True
    assert snapshot.context.broker is None
    assert snapshot.context.account_currency is None


def test_mapper_rejects_missing_connected_symbol_catalogue() -> None:
    with pytest.raises(TerminalMetadataMappingError, match="catalogue is unavailable"):
        map_terminal_snapshot(
            _terminal_info(),
            _account_info(),
            None,
            datetime(2026, 12, 27, tzinfo=UTC),
        )


@pytest.mark.parametrize(
    ("terminal_info", "message"),
    [
        ({"build": 5410, "connected": True}, "name"),
        ({"name": 123, "build": 5410, "connected": True}, "name"),
        ({"name": "MetaTrader 5", "connected": True}, "build/version"),
        ({"name": "MetaTrader 5", "build": True, "connected": True}, "build/version"),
        ({"name": "MetaTrader 5", "build": " ", "connected": True}, "build/version"),
    ],
)
def test_mapper_rejects_missing_or_invalid_terminal_identity_fields(
    terminal_info: dict[str, object], message: str
) -> None:
    with pytest.raises(TerminalMetadataMappingError, match=message):
        map_terminal_snapshot(
            terminal_info,
            _account_info(),
            (),
            datetime(2026, 12, 27, tzinfo=UTC),
        )


def test_mapper_rejects_invalid_connection_state() -> None:
    with pytest.raises(TerminalMetadataMappingError, match="connection state"):
        map_terminal_snapshot(
            {"name": "MetaTrader 5", "build": 5410, "connected": "yes"},
            _account_info(),
            (),
            datetime(2026, 12, 27, tzinfo=UTC),
        )


def test_mapper_preserves_partial_broker_identity_as_unknown() -> None:
    account = {"company": "Broker only", "currency": "USD"}
    snapshot = map_terminal_snapshot(
        _terminal_info(),
        account,
        (),
        datetime(2026, 12, 27, tzinfo=UTC),
    )
    assert snapshot.context.broker is None
    assert snapshot.context.account_currency == "USD"


def test_mapper_preserves_unknown_non_fx_precision_and_currencies() -> None:
    snapshot = map_terminal_snapshot(
        _terminal_info(),
        _account_info(),
        (
            _symbol(
                name="US500.cash",
                description="US 500 cash index",
                currency_base=None,
                currency_profit="USD",
                currency_margin="USD",
                digits=None,
                point=0,
                trade_tick_size=None,
                trade_contract_size=0,
                path="",
            ),
        ),
        datetime(2026, 12, 27, tzinfo=UTC),
    )
    instrument = snapshot.instruments[0]
    assert instrument.base_currency is None
    assert instrument.quote_currency is None
    assert instrument.digits is None
    assert instrument.point is None
    assert instrument.tick_size is None
    assert instrument.contract_size is None
    assert instrument.path is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("point", -0.1),
        ("trade_tick_size", "not-a-number"),
        ("trade_contract_size", float("inf")),
        ("point", True),
    ],
)
def test_mapper_rejects_invalid_precision_values(field: str, value: object) -> None:
    with pytest.raises(TerminalMetadataMappingError):
        map_terminal_snapshot(
            _terminal_info(),
            _account_info(),
            (_symbol(**{field: value}),),
            datetime(2026, 12, 27, tzinfo=UTC),
        )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("company", 12),
        ("server", 12),
        ("currency", 12),
    ],
)
def test_mapper_rejects_non_text_account_metadata(field: str, value: object) -> None:
    account = _account_info()
    account[field] = value
    with pytest.raises(TerminalMetadataMappingError):
        map_terminal_snapshot(
            _terminal_info(),
            account,
            (),
            datetime(2026, 12, 27, tzinfo=UTC),
        )


def test_mapper_rejects_invalid_account_currency() -> None:
    account = _account_info()
    account["currency"] = "EURO/USD"
    with pytest.raises(ValueError, match="account_currency"):
        map_terminal_snapshot(
            _terminal_info(),
            account,
            (),
            datetime(2026, 12, 27, tzinfo=UTC),
        )


def test_mapper_rejects_invalid_symbol_row() -> None:
    with pytest.raises(TerminalMetadataMappingError, match="row must be a mapping"):
        map_terminal_snapshot(
            _terminal_info(),
            _account_info(),
            (None,),  # type: ignore[arg-type]
            datetime(2026, 12, 27, tzinfo=UTC),
        )


@pytest.mark.parametrize("digits", ["5", True])
def test_mapper_rejects_non_integer_digit_fields(digits: object) -> None:
    with pytest.raises(TerminalMetadataMappingError, match="must be an integer"):
        map_terminal_snapshot(
            _terminal_info(),
            _account_info(),
            (_symbol(digits=digits),),
            datetime(2026, 12, 27, tzinfo=UTC),
        )
