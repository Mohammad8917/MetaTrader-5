import pytest

import mt5.connection.client as client_module
from core.errors import MT5OperationError, MT5UnavailableError
from mt5.connection import MT5Client, ReconnectPolicy


class FakeMT5:
    def __init__(self) -> None:
        self.initialize_result = True
        self.terminal_result = object()
        self.initialize_error: Exception | None = None
        self.terminal_error: Exception | None = None
        self.shutdown_error: Exception | None = None
        self.operation_result: object = ("ok",)
        self.operation_error: Exception | None = None
        self.initialized = 0
        self.shutdowns = 0
        self.calls: list[str] = []

    def initialize(self, **kwargs: object) -> bool:
        self.initialized += 1
        self.calls.append(f"initialize:{kwargs}")
        if self.initialize_error:
            raise self.initialize_error
        return self.initialize_result

    def terminal_info(self) -> object:
        self.calls.append("terminal_info")
        if self.terminal_error:
            raise self.terminal_error
        return self.terminal_result

    def shutdown(self) -> None:
        self.shutdowns += 1
        if self.shutdown_error:
            raise self.shutdown_error

    def last_error(self) -> tuple[int, str]:
        return (-1, "fake error")

    def symbol_info(self, name: str) -> object:
        self.calls.append(f"symbol_info:{name}")
        if self.operation_error:
            raise self.operation_error
        return self.operation_result

    def symbols_get(self) -> tuple[object, ...]:
        return ()


def install_api(monkeypatch: pytest.MonkeyPatch, api: FakeMT5) -> None:
    monkeypatch.setattr(client_module.importlib, "import_module", lambda name: api)


def test_connect_with_optional_terminal_path_and_idempotence(monkeypatch: pytest.MonkeyPatch) -> None:
    api = FakeMT5()
    install_api(monkeypatch, api)
    client = MT5Client(terminal_path="C:/terminal64.exe")
    client.connect()
    client.connect()
    assert client.connected
    assert api.initialized == 1
    assert "initialize:{'path': 'C:/terminal64.exe'}" in api.calls
    client.close()
    assert not client.connected
    assert api.shutdowns == 1


def test_connect_without_path(monkeypatch: pytest.MonkeyPatch) -> None:
    api = FakeMT5()
    install_api(monkeypatch, api)
    MT5Client().connect()
    assert "initialize:{}" in api.calls


def test_missing_package_and_initialize_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        client_module.importlib,
        "import_module",
        lambda _: (_ for _ in ()).throw(ImportError()),
    )
    with pytest.raises(MT5UnavailableError, match="not installed"):
        MT5Client().connect()
    api = FakeMT5()
    api.initialize_result = False
    install_api(monkeypatch, api)
    with pytest.raises(MT5UnavailableError, match="initialize failed"):
        MT5Client().connect()
    api = FakeMT5()
    api.initialize_error = RuntimeError("failure")
    install_api(monkeypatch, api)
    with pytest.raises(MT5UnavailableError, match="raised an exception"):
        MT5Client().connect()


def test_stale_connection_is_shutdown_and_reinitialized(monkeypatch: pytest.MonkeyPatch) -> None:
    api = FakeMT5()
    api.terminal_result = None
    install_api(monkeypatch, api)
    client = MT5Client()
    client._api = api  # type: ignore[assignment]
    client._connected = True
    client.connect()
    assert api.shutdowns == 1
    assert api.initialized == 1
    assert client.connected


def test_stale_connection_recovers_after_health_and_shutdown_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    api = FakeMT5()
    api.terminal_error = RuntimeError("health check")
    api.shutdown_error = RuntimeError("stale shutdown")
    install_api(monkeypatch, api)
    client = MT5Client()
    client._api = api  # type: ignore[assignment]
    client._connected = True
    client.connect()
    assert api.initialized == 1
    assert client.connected


def test_stale_connection_recovers_after_health_and_shutdown_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    api = FakeMT5()
    api.terminal_error = RuntimeError("health check")
    api.shutdown_error = RuntimeError("stale shutdown")
    install_api(monkeypatch, api)
    client = MT5Client()
    client._api = api  # type: ignore[assignment]
    client._connected = True
    client.connect()
    assert api.initialized == 1
    assert client.connected


def test_require_connection_rejects_disconnected_and_unhealthy(monkeypatch: pytest.MonkeyPatch) -> None:
    api = FakeMT5()
    install_api(monkeypatch, api)
    client = MT5Client()
    with pytest.raises(MT5UnavailableError):
        client.require_connection()
    client.connect()
    api.terminal_result = None
    with pytest.raises(MT5UnavailableError, match="unavailable"):
        client.require_connection()
    assert not client.connected


def test_health_check_exception_marks_client_disconnected(monkeypatch: pytest.MonkeyPatch) -> None:
    api = FakeMT5()
    install_api(monkeypatch, api)
    client = MT5Client()
    client.connect()
    api.terminal_error = RuntimeError("offline")
    with pytest.raises(MT5UnavailableError, match="health check"):
        client.require_connection()
    assert not client.connected


def test_call_allows_only_read_only_operations(monkeypatch: pytest.MonkeyPatch) -> None:
    api = FakeMT5()
    install_api(monkeypatch, api)
    client = MT5Client()
    with pytest.raises(MT5OperationError):
        client.call("order_send", {})
    client.connect()
    assert client.call("symbol_info", "EURUSD") == ("ok",)
    with pytest.raises(MT5OperationError, match="no data"):
        api.operation_result = None
        client.call("symbol_info", "EURUSD")
    api.operation_result = object()
    api.operation_error = RuntimeError("bad")
    with pytest.raises(MT5OperationError, match="raised"):
        client.call("symbol_info", "EURUSD")


def test_call_missing_method_and_last_error_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    api = FakeMT5()
    install_api(monkeypatch, api)
    client = MT5Client()
    client.connect()
    with pytest.raises(MT5OperationError, match="unavailable"):
        client.call("copy_rates_from")
    api.last_error = lambda: (_ for _ in ()).throw(RuntimeError())
    api.operation_result = None
    with pytest.raises(MT5OperationError, match="last_error"):
        client.call("symbol_info", "EURUSD")


def test_close_marks_disconnected_even_if_shutdown_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    api = FakeMT5()
    install_api(monkeypatch, api)
    client = MT5Client()
    client.connect()
    api.shutdown_error = RuntimeError("shutdown")
    with pytest.raises(MT5OperationError, match="shutdown"):
        client.close()
    assert not client.connected
    client.close()


def test_context_manager_closes_connection(monkeypatch: pytest.MonkeyPatch) -> None:
    api = FakeMT5()
    install_api(monkeypatch, api)
    with MT5Client() as client:
        assert client.connected
    assert not client.connected
    assert api.shutdowns == 1


def test_client_rejects_invalid_terminal_path() -> None:
    with pytest.raises(ValueError):
        MT5Client(terminal_path=" ")


def test_reconnect_policy_delays_and_caps() -> None:
    policy = ReconnectPolicy(max_attempts=4, initial_delay_seconds=2, max_delay_seconds=5)
    assert [policy.delay_for(i) for i in range(1, 5)] == [2, 4, 5, 5]
    for attempt in (0, 5, True, 1.5):
        with pytest.raises(ValueError):
            policy.delay_for(attempt)  # type: ignore[arg-type]
    huge_policy = ReconnectPolicy(
        max_attempts=1000, initial_delay_seconds=1, max_delay_seconds=10,
        multiplier=1e308,
    )
    assert huge_policy.delay_for(1000) == 10


@pytest.mark.parametrize(
    "kwargs",
    [
        {"max_attempts": 0},
        {"max_attempts": True},
        {"initial_delay_seconds": -1},
        {"max_delay_seconds": float("inf")},
        {"multiplier": 0.5},
        {"multiplier": float("nan")},
    ],
)
def test_reconnect_policy_rejects_invalid_configuration(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        ReconnectPolicy(**kwargs)  # type: ignore[arg-type]
