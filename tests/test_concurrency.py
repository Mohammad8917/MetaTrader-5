"""Concurrency tests for the MT5 client lifecycle lock.

Responsibility: verify serialized access to the shared MT5 terminal adapter.
Version: v1.00
Python: 3.13.17+
"""
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from time import sleep

import mt5.connection.client as client_module
from mt5.connection import MT5Client


class ConcurrentFakeMT5:
    def __init__(self) -> None:
        self.guard = Lock()
        self.active_calls = 0
        self.maximum_active_calls = 0
        self.initialize_count = 0
        self.shutdown_count = 0

    def initialize(self, **kwargs: object) -> bool:
        self.initialize_count += 1
        return True

    def terminal_info(self) -> object:
        return object()

    def symbol_info(self, symbol: str) -> object:
        with self.guard:
            self.active_calls += 1
            self.maximum_active_calls = max(
                self.maximum_active_calls, self.active_calls
            )
        sleep(0.001)
        with self.guard:
            self.active_calls -= 1
        return {"name": symbol}

    def shutdown(self) -> None:
        self.shutdown_count += 1

    def last_error(self) -> tuple[int, str]:
        return (0, "ok")


def test_many_threads_share_one_serialized_mt5_client(monkeypatch) -> None:
    api = ConcurrentFakeMT5()
    monkeypatch.setattr(
        client_module.importlib, "import_module", lambda name: api
    )
    client = MT5Client()
    client.connect()

    def read_symbol(index: int) -> object:
        return client.call("symbol_info", f"SYMBOL-{index}")

    with ThreadPoolExecutor(max_workers=32) as executor:
        results = list(executor.map(read_symbol, range(256)))

    assert len(results) == 256
    assert results[0] == {"name": "SYMBOL-0"}
    assert results[-1] == {"name": "SYMBOL-255"}
    assert api.maximum_active_calls == 1
    assert api.initialize_count == 1

    client.close()
    assert api.shutdown_count == 1
