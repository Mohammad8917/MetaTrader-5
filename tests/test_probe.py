import runpy
import sys
from types import SimpleNamespace

import pytest

import scripts.probe_mt5 as probe_module
from core.errors import MT5OperationError, MT5UnavailableError


class FakeClient:
    def __init__(
        self,
        *,
        terminal_path: str | None = None,
        connect_error: Exception | None = None,
        close_error: Exception | None = None,
    ) -> None:
        self.terminal_path = terminal_path
        self.connect_error = connect_error
        self.close_error = close_error
        self.closed = False

    def connect(self) -> None:
        if self.connect_error:
            raise self.connect_error

    def call(self, operation: str) -> object:
        assert operation == "terminal_info"
        return SimpleNamespace(name="MetaTrader 5", build=5000)

    def close(self) -> None:
        self.closed = True
        if self.close_error:
            raise self.close_error


def test_probe_success_reports_safe_terminal_summary(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    instances: list[FakeClient] = []

    def factory(*, terminal_path: str | None = None) -> FakeClient:
        client = FakeClient(terminal_path=terminal_path)
        instances.append(client)
        return client

    monkeypatch.setattr(probe_module, "MT5Client", factory)
    assert probe_module.main(["--terminal-path", "C:/terminal64.exe"]) == 0
    output = capsys.readouterr().out
    assert "MT5 connected" in output
    assert "MetaTrader 5" in output
    assert "5000" in output
    assert instances[0].closed
    assert instances[0].terminal_path == "C:/terminal64.exe"


def test_probe_connection_failure_returns_two_and_closes(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    client = FakeClient(connect_error=MT5UnavailableError("offline"))
    monkeypatch.setattr(probe_module, "MT5Client", lambda **_: client)
    assert probe_module.main([]) == 2
    assert "MT5 unavailable: offline" in capsys.readouterr().err
    assert client.closed


def test_probe_shutdown_failure_returns_two(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    client = FakeClient(close_error=MT5OperationError("shutdown"))
    monkeypatch.setattr(probe_module, "MT5Client", lambda **_: client)
    assert probe_module.main([]) == 2
    assert "MT5 shutdown error" in capsys.readouterr().err


def test_probe_rejects_unknown_cli_arguments() -> None:
    with pytest.raises(SystemExit) as exc_info:
        probe_module.main(["--unknown"])
    assert exc_info.value.code == 2


def test_probe_module_entry_point(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["probe_mt5", "--unknown"])
    with pytest.raises(SystemExit) as exc_info:
        runpy.run_path("scripts/probe_mt5.py", run_name="__main__")
    assert exc_info.value.code == 2
