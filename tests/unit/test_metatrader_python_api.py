from __future__ import annotations

from typing import TYPE_CHECKING, Any, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Sequence

    from metatrader.application.ports.terminal_observation import TerminalObservationPort

import pytest

from metatrader.adapters.metatrader import python_api
from metatrader.adapters.metatrader.python_api import (
    MetaTrader5ConnectionError,
    MetaTrader5DependencyError,
    MetaTrader5ObservationAdapter,
    _shutdown_session,
)


class TerminalRecord(NamedTuple):
    name: str = "MetaTrader 5"
    build: int = 5410
    connected: bool | None = True


class AccountRecord(NamedTuple):
    company: str = "Example Broker"
    server: str = "Demo-Server"
    currency: str = "EUR"


class SymbolRecord(NamedTuple):
    name: str = "EURUSD.a"
    description: str = "Euro vs US Dollar"
    currency_base: str = "EUR"
    currency_profit: str = "USD"
    currency_margin: str = "EUR"
    digits: int = 5
    point: float = 0.00001
    trade_tick_size: float = 0.00001
    trade_contract_size: float = 100000.0
    path: str = "Forex\\Majors"


class FakeMetaTrader5:
    def __init__(self) -> None:
        self.initialize_result = True
        self.initialize_error: Exception | None = None
        self.terminal: object | None = TerminalRecord()
        self.terminal_error: Exception | None = None
        self.account: object | None = AccountRecord()
        self.account_error: Exception | None = None
        self.symbols: Sequence[object] | None = (SymbolRecord(),)
        self.symbols_error: Exception | None = None
        self.shutdown_error: Exception | None = None
        self.last_error_error: Exception | None = None
        self.initialize_calls: list[tuple[tuple[object, ...], dict[str, object]]] = []
        self.shutdown_calls = 0

    def initialize(self, *args: object, **kwargs: object) -> bool:
        self.initialize_calls.append((args, kwargs))
        if self.initialize_error is not None:
            raise self.initialize_error
        return self.initialize_result

    def shutdown(self) -> None:
        self.shutdown_calls += 1
        if self.shutdown_error is not None:
            raise self.shutdown_error

    def terminal_info(self) -> object | None:
        if self.terminal_error is not None:
            raise self.terminal_error
        return self.terminal

    def account_info(self) -> object | None:
        if self.account_error is not None:
            raise self.account_error
        return self.account

    def symbols_get(self) -> Sequence[object] | None:
        if self.symbols_error is not None:
            raise self.symbols_error
        return self.symbols

    def last_error(self) -> object:
        if self.last_error_error is not None:
            raise self.last_error_error
        return (-1, "fake failure")


def test_capture_snapshot_maps_allowlisted_data_and_detaches() -> None:
    fake = FakeMetaTrader5()
    credential_sentinel = "must-not-be-copied"
    fake.account = {
        "company": "Example Broker",
        "server": "Demo-Server",
        "currency": "EUR",
        "login": 123456,
        "password": credential_sentinel,
    }
    snapshot = MetaTrader5ObservationAdapter(api=fake).capture_snapshot()

    assert snapshot.context.product == "MetaTrader 5"
    assert snapshot.context.connected is True
    assert snapshot.context.broker is not None
    assert snapshot.context.broker.server == "Demo-Server"
    assert snapshot.instruments[0].symbol == "EURUSD.a"
    assert credential_sentinel not in repr(snapshot)
    assert fake.initialize_calls == [((), {"timeout": 15000})]
    assert fake.shutdown_calls == 1


def test_adapter_satisfies_existing_terminal_observation_port() -> None:
    fake = FakeMetaTrader5()
    port: TerminalObservationPort = MetaTrader5ObservationAdapter(api=fake)

    assert port.capture_snapshot().context.connected is True
    assert port.inspect_instrument("EURUSD.a") is not None


def test_explicit_terminal_path_is_used() -> None:
    fake = FakeMetaTrader5()
    adapter = MetaTrader5ObservationAdapter("C:/MT5/terminal64.exe", api=fake)

    adapter.capture_snapshot()

    assert fake.initialize_calls == [(("C:/MT5/terminal64.exe",), {"timeout": 15000})]


@pytest.mark.parametrize("timeout", [0, -1, float("nan"), float("inf"), True, "bad"])
def test_invalid_timeout_is_rejected(timeout: object) -> None:
    with pytest.raises(ValueError, match="finite and positive"):
        MetaTrader5ObservationAdapter(timeout_seconds=timeout)  # type: ignore[arg-type]


def test_timeout_is_rounded_up_to_at_least_one_millisecond() -> None:
    fake = FakeMetaTrader5()
    adapter = MetaTrader5ObservationAdapter(timeout_seconds=0.0001, api=fake)

    adapter.capture_snapshot()

    assert fake.initialize_calls[0][1]["timeout"] == 1


def test_timeout_upper_bound_is_enforced() -> None:
    with pytest.raises(ValueError, match="timeout range"):
        MetaTrader5ObservationAdapter(timeout_seconds=3_000_000)


def test_empty_terminal_path_is_rejected() -> None:
    with pytest.raises(ValueError, match="terminal_path"):
        MetaTrader5ObservationAdapter(terminal_path=" ")


def test_missing_optional_package_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    def missing(_: str) -> Any:
        raise ModuleNotFoundError("missing")

    monkeypatch.setattr(python_api, "import_module", missing)

    with pytest.raises(MetaTrader5DependencyError, match="optional MetaTrader5 package"):
        MetaTrader5ObservationAdapter().capture_snapshot()


def test_optional_package_import_success(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeMetaTrader5()
    monkeypatch.setattr(python_api, "import_module", lambda _: fake)

    snapshot = MetaTrader5ObservationAdapter().capture_snapshot()

    assert snapshot.context.connected is True


def test_initialize_false_includes_last_error() -> None:
    fake = FakeMetaTrader5()
    fake.initialize_result = False

    with pytest.raises(MetaTrader5ConnectionError, match="fake failure"):
        MetaTrader5ObservationAdapter(api=fake).capture_snapshot()

    assert fake.shutdown_calls == 0


def test_initialize_exception_is_wrapped() -> None:
    fake = FakeMetaTrader5()
    fake.initialize_error = RuntimeError("native failure")

    with pytest.raises(MetaTrader5ConnectionError, match="initialize raised"):
        MetaTrader5ObservationAdapter(api=fake).capture_snapshot()


def test_last_error_failure_is_safely_reported() -> None:
    fake = FakeMetaTrader5()
    fake.initialize_result = False
    fake.last_error_error = RuntimeError("diagnostic failure")

    with pytest.raises(MetaTrader5ConnectionError, match="unavailable"):
        MetaTrader5ObservationAdapter(api=fake).capture_snapshot()


def test_missing_terminal_info_is_rejected_and_detached() -> None:
    fake = FakeMetaTrader5()
    fake.terminal = None

    with pytest.raises(MetaTrader5ConnectionError, match="terminal_info is unavailable"):
        MetaTrader5ObservationAdapter(api=fake).capture_snapshot()

    assert fake.shutdown_calls == 1


@pytest.mark.parametrize("connected", [False, None])
def test_unconfirmed_terminal_connection_is_rejected(connected: bool | None) -> None:
    fake = FakeMetaTrader5()
    fake.terminal = TerminalRecord(connected=connected)

    with pytest.raises(MetaTrader5ConnectionError, match="not confirmed connected"):
        MetaTrader5ObservationAdapter(api=fake).capture_snapshot()


def test_terminal_info_query_exception_is_wrapped() -> None:
    fake = FakeMetaTrader5()
    fake.terminal_error = RuntimeError("terminal query failed")

    with pytest.raises(MetaTrader5ConnectionError, match="terminal_info query failed"):
        MetaTrader5ObservationAdapter(api=fake).capture_snapshot()


def test_invalid_terminal_info_shape_is_rejected() -> None:
    fake = FakeMetaTrader5()
    fake.terminal = object()

    with pytest.raises(MetaTrader5ConnectionError, match="unsupported shape"):
        MetaTrader5ObservationAdapter(api=fake).capture_snapshot()


def test_mapping_responses_are_accepted_directly() -> None:
    fake = FakeMetaTrader5()
    fake.terminal = {"name": "MetaTrader 5", "build": 5410, "connected": True}
    fake.account = {"company": "Example Broker", "server": "Demo-Server", "currency": "EUR"}
    fake.symbols = (
        {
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
        },
    )

    snapshot = MetaTrader5ObservationAdapter(api=fake).capture_snapshot()

    assert snapshot.instruments[0].symbol == "EURUSD.a"


def test_invalid_asdict_result_is_rejected() -> None:
    class BadRecord:
        def _asdict(self) -> object:
            return []

    fake = FakeMetaTrader5()
    fake.terminal = BadRecord()

    with pytest.raises(MetaTrader5ConnectionError, match="unsupported shape"):
        MetaTrader5ObservationAdapter(api=fake).capture_snapshot()


def test_missing_account_info_remains_unknown() -> None:
    fake = FakeMetaTrader5()
    fake.account = None

    snapshot = MetaTrader5ObservationAdapter(api=fake).capture_snapshot()

    assert snapshot.context.broker is None
    assert snapshot.context.account_currency is None


def test_account_info_query_exception_is_wrapped() -> None:
    fake = FakeMetaTrader5()
    fake.account_error = RuntimeError("account query failed")

    with pytest.raises(MetaTrader5ConnectionError, match="account_info query failed"):
        MetaTrader5ObservationAdapter(api=fake).capture_snapshot()


def test_invalid_account_info_shape_is_rejected() -> None:
    fake = FakeMetaTrader5()
    fake.account = object()

    with pytest.raises(MetaTrader5ConnectionError, match="unsupported shape"):
        MetaTrader5ObservationAdapter(api=fake).capture_snapshot()


def test_missing_symbol_catalogue_is_rejected() -> None:
    fake = FakeMetaTrader5()
    fake.symbols = None

    with pytest.raises(MetaTrader5ConnectionError, match="catalogue is unavailable"):
        MetaTrader5ObservationAdapter(api=fake).capture_snapshot()


def test_invalid_symbol_catalogue_shape_is_rejected() -> None:
    fake = FakeMetaTrader5()
    fake.symbols = "invalid"  # type: ignore[assignment]

    with pytest.raises(MetaTrader5ConnectionError, match="unsupported shape"):
        MetaTrader5ObservationAdapter(api=fake).capture_snapshot()


def test_symbols_get_exception_is_wrapped() -> None:
    fake = FakeMetaTrader5()
    fake.symbols_error = RuntimeError("catalogue query failed")

    with pytest.raises(MetaTrader5ConnectionError, match="symbols_get query failed"):
        MetaTrader5ObservationAdapter(api=fake).capture_snapshot()


def test_invalid_symbol_row_is_rejected() -> None:
    fake = FakeMetaTrader5()
    fake.symbols = (object(),)

    with pytest.raises(MetaTrader5ConnectionError, match="unsupported shape"):
        MetaTrader5ObservationAdapter(api=fake).capture_snapshot()


def test_empty_symbol_catalogue_is_valid() -> None:
    fake = FakeMetaTrader5()
    fake.symbols = ()

    snapshot = MetaTrader5ObservationAdapter(api=fake).capture_snapshot()

    assert snapshot.instruments == ()


def test_shutdown_failure_is_reported_after_success() -> None:
    fake = FakeMetaTrader5()
    fake.shutdown_error = RuntimeError("shutdown failure")

    with pytest.raises(MetaTrader5ConnectionError, match="shutdown failed"):
        MetaTrader5ObservationAdapter(api=fake).capture_snapshot()


def test_shutdown_failure_does_not_mask_primary_error() -> None:
    fake = FakeMetaTrader5()
    fake.terminal = None
    fake.shutdown_error = RuntimeError("shutdown failure")

    with pytest.raises(MetaTrader5ConnectionError, match="terminal_info is unavailable"):
        MetaTrader5ObservationAdapter(api=fake).capture_snapshot()


def test_inspect_instrument_requires_exact_native_symbol() -> None:
    fake = FakeMetaTrader5()
    adapter = MetaTrader5ObservationAdapter(api=fake)

    assert adapter.inspect_instrument("EURUSD.a") is not None
    assert adapter.inspect_instrument("EURUSD") is None


def test_inspect_blank_symbol_does_not_attach() -> None:
    fake = FakeMetaTrader5()

    assert MetaTrader5ObservationAdapter(api=fake).inspect_instrument("  ") is None
    assert fake.initialize_calls == []


def test_inspect_non_text_symbol_does_not_attach() -> None:
    fake = FakeMetaTrader5()

    result = MetaTrader5ObservationAdapter(api=fake).inspect_instrument(
        None  # type: ignore[arg-type]
    )
    assert result is None
    assert fake.initialize_calls == []


def test_shutdown_failure_is_attached_to_active_primary_error() -> None:
    fake = FakeMetaTrader5()
    fake.shutdown_error = RuntimeError("shutdown failure")
    primary_error = MetaTrader5ConnectionError("primary failure")

    _shutdown_session(fake, primary_error)

    assert primary_error.__notes__ == ["MT5 shutdown also failed while another error was active"]
    assert fake.shutdown_calls == 1


def test_adapter_uses_injected_shared_session_owner() -> None:
    fake = FakeMetaTrader5()
    owner = python_api.MetaTrader5SessionOwner("C:/shared/terminal64.exe", 4321)
    adapter = MetaTrader5ObservationAdapter(api=fake, session_owner=owner)

    assert adapter.capture_snapshot().context.connected is True
    assert fake.initialize_calls == [
        (("C:/shared/terminal64.exe",), {"timeout": 4321})
    ]


def test_injected_session_owner_rejects_adapter_path_override() -> None:
    owner = python_api.MetaTrader5SessionOwner("C:/shared/terminal64.exe")

    with pytest.raises(ValueError, match="configured on session_owner"):
        MetaTrader5ObservationAdapter("C:/other/terminal64.exe", session_owner=owner)


def test_injected_session_owner_rejects_adapter_timeout_override() -> None:
    owner = python_api.MetaTrader5SessionOwner()

    with pytest.raises(ValueError, match="configured on session_owner"):
        MetaTrader5ObservationAdapter(timeout_seconds=10.0, session_owner=owner)
