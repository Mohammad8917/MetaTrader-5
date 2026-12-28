from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Lock

import pytest

from metatrader.adapters.metatrader.session import (
    MetaTrader5ConnectionError,
    MetaTrader5SessionOwner,
)


class FakeApi:
    def __init__(self) -> None:
        self.initialize_result: object = True
        self.initialize_error: Exception | None = None
        self.shutdown_error: Exception | None = None
        self.last_error_error: Exception | None = None
        self.initialize_calls: list[tuple[tuple[object, ...], dict[str, object]]] = []
        self.shutdown_calls = 0
        self.active_sessions = 0
        self.maximum_active_sessions = 0
        self._state_lock = Lock()

    def initialize(self, *args: object, **kwargs: object) -> bool:
        with self._state_lock:
            self.initialize_calls.append((args, kwargs))
            if self.initialize_error is not None:
                raise self.initialize_error
            if self.initialize_result is not True:
                return False
            self.active_sessions += 1
            self.maximum_active_sessions = max(
                self.maximum_active_sessions, self.active_sessions
            )
            return True

    def shutdown(self) -> None:
        with self._state_lock:
            self.shutdown_calls += 1
            self.active_sessions -= 1
            if self.shutdown_error is not None:
                raise self.shutdown_error

    def last_error(self) -> object:
        if self.last_error_error is not None:
            raise self.last_error_error
        return (-1, "controlled failure")


def test_owner_normalizes_path_and_exposes_timeout() -> None:
    owner = MetaTrader5SessionOwner(" C:/MT5/terminal64.exe ", 2500)

    assert owner.terminal_path == "C:/MT5/terminal64.exe"
    assert owner.timeout_ms == 2500


@pytest.mark.parametrize("path", ["", " ", 12, True])
def test_owner_rejects_invalid_terminal_path(path: object) -> None:
    with pytest.raises(ValueError, match="terminal_path"):
        MetaTrader5SessionOwner(path)  # type: ignore[arg-type]


@pytest.mark.parametrize("timeout", [0, -1, True, 1.5, "100", 2_147_483_648])
def test_owner_rejects_invalid_timeout(timeout: object) -> None:
    with pytest.raises(ValueError, match="timeout_ms"):
        MetaTrader5SessionOwner(timeout_ms=timeout)  # type: ignore[arg-type]


def test_session_uses_path_and_timeout_and_always_shuts_down() -> None:
    api = FakeApi()
    owner = MetaTrader5SessionOwner("C:/MT5/terminal64.exe", 4321)

    with owner.session(api) as active_api:
        assert active_api is api
        assert api.active_sessions == 1

    assert api.initialize_calls == [
        (("C:/MT5/terminal64.exe",), {"timeout": 4321})
    ]
    assert api.shutdown_calls == 1
    assert api.active_sessions == 0


def test_session_without_path_uses_no_positional_arguments() -> None:
    api = FakeApi()

    with MetaTrader5SessionOwner().session(api):
        pass

    assert api.initialize_calls == [((), {"timeout": 15_000})]


def test_initialize_exception_is_wrapped_and_does_not_shutdown() -> None:
    api = FakeApi()
    api.initialize_error = RuntimeError("native failure")

    with pytest.raises(MetaTrader5ConnectionError, match="initialize raised") as captured:
        with MetaTrader5SessionOwner().session(api):
            pytest.fail("session body must not run")

    assert isinstance(captured.value.__cause__, RuntimeError)
    assert api.shutdown_calls == 0


def test_initialize_false_reports_last_error_and_does_not_shutdown() -> None:
    api = FakeApi()
    api.initialize_result = False

    with pytest.raises(MetaTrader5ConnectionError, match="controlled failure"):
        with MetaTrader5SessionOwner().session(api):
            pytest.fail("session body must not run")

    assert api.shutdown_calls == 0
    assert api.active_sessions == 0


def test_initialize_non_boolean_truthy_value_is_rejected() -> None:
    api = FakeApi()
    api.initialize_result = 1

    with pytest.raises(MetaTrader5ConnectionError, match="initialize failed"):
        with MetaTrader5SessionOwner().session(api):
            pytest.fail("session body must not run")

    assert api.shutdown_calls == 0


def test_last_error_failure_is_reported_as_unavailable() -> None:
    api = FakeApi()
    api.initialize_result = False
    api.last_error_error = RuntimeError("diagnostic unavailable")

    with pytest.raises(MetaTrader5ConnectionError, match="unavailable"):
        with MetaTrader5SessionOwner().session(api):
            pytest.fail("session body must not run")


def test_shutdown_failure_after_success_is_reported() -> None:
    api = FakeApi()
    api.shutdown_error = RuntimeError("shutdown failed")

    with pytest.raises(MetaTrader5ConnectionError, match="shutdown failed") as captured:
        with MetaTrader5SessionOwner().session(api):
            pass

    assert isinstance(captured.value.__cause__, RuntimeError)
    assert api.shutdown_calls == 1
    assert api.active_sessions == 0


def test_shutdown_failure_does_not_mask_primary_exception() -> None:
    api = FakeApi()
    api.shutdown_error = RuntimeError("shutdown failed")
    primary = ValueError("primary query failure")

    with pytest.raises(ValueError, match="primary query failure") as captured:
        with MetaTrader5SessionOwner().session(api):
            raise primary

    assert captured.value is primary
    assert captured.value.__notes__ == [
        "MT5 shutdown also failed while another error was active"
    ]
    assert api.shutdown_calls == 1


def test_base_exception_still_triggers_shutdown() -> None:
    api = FakeApi()

    with pytest.raises(KeyboardInterrupt):
        with MetaTrader5SessionOwner().session(api):
            raise KeyboardInterrupt

    assert api.shutdown_calls == 1
    assert api.active_sessions == 0


def test_lock_is_released_after_initialize_failure() -> None:
    api = FakeApi()
    owner = MetaTrader5SessionOwner()
    api.initialize_error = RuntimeError("first attempt")
    with pytest.raises(MetaTrader5ConnectionError):
        with owner.session(api):
            pass

    api.initialize_error = None
    with owner.session(api):
        assert api.active_sessions == 1

    assert api.shutdown_calls == 1
    assert api.active_sessions == 0


def test_lock_serializes_distinct_owners_for_entire_session() -> None:
    api = FakeApi()
    owners = (
        MetaTrader5SessionOwner("C:/MT5/one.exe"),
        MetaTrader5SessionOwner("C:/MT5/two.exe"),
    )
    start = Barrier(3)

    def use_owner(owner: MetaTrader5SessionOwner) -> None:
        start.wait()
        with owner.session(api):
            time.sleep(0.02)

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(use_owner, owner) for owner in owners]
        start.wait()
        for future in futures:
            future.result(timeout=5)

    assert api.maximum_active_sessions == 1
    assert api.initialize_calls == [
        (("C:/MT5/one.exe",), {"timeout": 15_000}),
        (("C:/MT5/two.exe",), {"timeout": 15_000}),
    ] or api.initialize_calls == [
        (("C:/MT5/two.exe",), {"timeout": 15_000}),
        (("C:/MT5/one.exe",), {"timeout": 15_000}),
    ]
    assert api.shutdown_calls == 2
    assert api.active_sessions == 0
