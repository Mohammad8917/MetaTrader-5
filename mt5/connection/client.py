"""Lazy MetaTrader5 Python-package adapter.

Responsibility: own terminal initialization, connectivity checks, and shutdown only.
Version: v1.00
Python: 3.13.17+
"""
from __future__ import annotations

import importlib
from types import ModuleType
from typing import Any

from core.errors import MT5OperationError, MT5UnavailableError


class MT5Client:
    """Thin adapter over the official MetaTrader5 Python package."""

    def __init__(self, *, terminal_path: str | None = None) -> None:
        self._terminal_path = terminal_path
        self._api: ModuleType | None = None
        self._connected = False

    def _load_api(self) -> ModuleType:
        if self._api is None:
            try:
                self._api = importlib.import_module("MetaTrader5")
            except ImportError as exc:
                raise MT5UnavailableError(
                    "The official MetaTrader5 Python package is not installed"
                ) from exc
        return self._api

    @property
    def connected(self) -> bool:
        return self._connected

    def connect(self) -> None:
        api = self._load_api()
        kwargs: dict[str, Any] = {}
        if self._terminal_path:
            kwargs["path"] = self._terminal_path
        if not api.initialize(**kwargs):
            self._connected = False
            raise MT5UnavailableError(f"MT5 initialize failed: {api.last_error()!r}")
        self._connected = True

    def require_connection(self) -> ModuleType:
        if not self._connected:
            raise MT5UnavailableError("MT5 terminal is not connected")
        api = self._load_api()
        if not api.terminal_info():
            self._connected = False
            raise MT5UnavailableError(f"MT5 terminal is unavailable: {api.last_error()!r}")
        return api

    def call(self, operation: str, *args: Any, **kwargs: Any) -> Any:
        api = self.require_connection()
        method = getattr(api, operation, None)
        if method is None or not callable(method):
            raise MT5OperationError(f"Unsupported MT5 operation: {operation}")
        result = method(*args, **kwargs)
        if result is None:
            raise MT5OperationError(
                f"MT5 operation {operation!r} returned no data: {api.last_error()!r}"
            )
        return result

    def close(self) -> None:
        if self._api is not None and self._connected:
            self._api.shutdown()
        self._connected = False

    def __enter__(self) -> MT5Client:
        self.connect()
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        self.close()
