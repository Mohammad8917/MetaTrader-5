from __future__ import annotations

from collections.abc import Mapping, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime
from importlib import import_module
from math import isfinite
from threading import Lock
from typing import TYPE_CHECKING, Protocol, cast

from metatrader.adapters.metatrader.metadata_mapper import map_terminal_snapshot

if TYPE_CHECKING:
    from collections.abc import Iterator

    from metatrader.domain.market_data.terminal_context import (
        InstrumentDescriptor,
        TerminalSnapshot,
    )

_PROCESS_LOCK = Lock()
_MAX_TIMEOUT_MS = 2_147_483_647


class MetaTrader5DependencyError(RuntimeError):
    """Raised when the optional MetaTrader5 Python package is unavailable."""


class MetaTrader5ConnectionError(RuntimeError):
    """Raised when the local terminal cannot provide a valid observation."""


class MetaTrader5Api(Protocol):
    """Minimal read-only surface required from the official MetaTrader5 module."""

    def initialize(self, *args: object, **kwargs: object) -> bool: ...

    def shutdown(self) -> None: ...

    def terminal_info(self) -> object | None: ...

    def account_info(self) -> object | None: ...

    def symbols_get(self) -> Sequence[object] | None: ...

    def last_error(self) -> object: ...


def _to_mapping(value: object, field_name: str) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast("Mapping[str, object]", value)
    as_dict = getattr(value, "_asdict", None)
    if callable(as_dict):
        mapped = as_dict()
        if isinstance(mapped, Mapping):
            return cast("Mapping[str, object]", mapped)
    raise MetaTrader5ConnectionError(f"MT5 {field_name} response has an unsupported shape")


def _shutdown_session(api: MetaTrader5Api, primary_error: BaseException | None) -> None:
    try:
        api.shutdown()
    except Exception as exc:
        if primary_error is None:
            raise MetaTrader5ConnectionError("MT5 shutdown failed") from exc
        primary_error.add_note("MT5 shutdown also failed while another error was active")


class MetaTrader5ObservationAdapter:
    """Read-only adapter over MetaQuotes' process-global MetaTrader5 Python API.

    It attaches to the already-running terminal, captures only allowlisted
    terminal/account/symbol metadata, and always detaches the Python API session.
    No order, position mutation, or trade-execution method is exposed.
    """

    def __init__(
        self,
        terminal_path: str | None = None,
        timeout_seconds: float = 15.0,
        api: MetaTrader5Api | None = None,
    ) -> None:
        if terminal_path is not None:
            if not isinstance(terminal_path, str) or not terminal_path.strip():
                raise ValueError("terminal_path must be non-empty text when supplied")
            terminal_path = terminal_path.strip()
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not isfinite(timeout_seconds)
            or timeout_seconds <= 0
        ):
            raise ValueError("timeout_seconds must be finite and positive")
        timeout_ms = max(1, int(timeout_seconds * 1000))
        if timeout_ms > _MAX_TIMEOUT_MS:
            raise ValueError("timeout_seconds exceeds the supported MT5 timeout range")
        self._terminal_path = terminal_path
        self._timeout_ms = timeout_ms
        self._api = api

    def _load_api(self) -> MetaTrader5Api:
        if self._api is not None:
            return self._api
        try:
            module = import_module("MetaTrader5")
        except ImportError as exc:
            raise MetaTrader5DependencyError(
                "The optional MetaTrader5 package is not installed. "
                "Install the Windows x64 MetaTrader5 wheel for the active Python version."
            ) from exc
        return cast("MetaTrader5Api", module)

    @staticmethod
    def _last_error(api: MetaTrader5Api) -> str:
        try:
            return str(api.last_error())
        except Exception:
            return "unavailable"

    @contextmanager
    def _session(self, api: MetaTrader5Api) -> Iterator[MetaTrader5Api]:
        with _PROCESS_LOCK:
            args = (self._terminal_path,) if self._terminal_path is not None else ()
            try:
                initialized = api.initialize(*args, timeout=self._timeout_ms)
            except Exception as exc:
                raise MetaTrader5ConnectionError("MT5 initialize raised an exception") from exc
            if initialized is not True:
                raise MetaTrader5ConnectionError(f"MT5 initialize failed: {self._last_error(api)}")
            primary_error: BaseException | None = None
            try:
                yield api
            except BaseException as exc:
                primary_error = exc
                raise
            finally:
                _shutdown_session(api, primary_error)

    def capture_snapshot(self) -> TerminalSnapshot:
        api = self._load_api()
        with self._session(api) as session:
            try:
                terminal_raw = session.terminal_info()
            except Exception as exc:
                raise MetaTrader5ConnectionError("MT5 terminal_info query failed") from exc
            if terminal_raw is None:
                raise MetaTrader5ConnectionError("MT5 terminal_info is unavailable")
            terminal_info = _to_mapping(terminal_raw, "terminal_info")
            if terminal_info.get("connected") is not True:
                raise MetaTrader5ConnectionError("MT5 terminal is not confirmed connected")

            try:
                account_raw = session.account_info()
            except Exception as exc:
                raise MetaTrader5ConnectionError("MT5 account_info query failed") from exc
            account_info = None if account_raw is None else _to_mapping(account_raw, "account_info")

            try:
                symbols_raw = session.symbols_get()
            except Exception as exc:
                raise MetaTrader5ConnectionError("MT5 symbols_get query failed") from exc
            if symbols_raw is None:
                raise MetaTrader5ConnectionError("MT5 symbol catalogue is unavailable")
            if not isinstance(symbols_raw, Sequence) or isinstance(
                symbols_raw, (str, bytes, bytearray)
            ):
                raise MetaTrader5ConnectionError("MT5 symbol catalogue has an unsupported shape")
            symbols = tuple(_to_mapping(item, "symbol row") for item in symbols_raw)
            return map_terminal_snapshot(
                terminal_info,
                account_info,
                symbols,
                datetime.now(UTC),
            )

    def inspect_instrument(self, symbol: str) -> InstrumentDescriptor | None:
        if not isinstance(symbol, str) or not symbol.strip():
            return None
        requested_symbol = symbol.strip()
        snapshot = self.capture_snapshot()
        return next(
            (item for item in snapshot.instruments if item.symbol == requested_symbol),
            None,
        )
