from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from importlib import import_module
from math import isfinite
from typing import TYPE_CHECKING, cast

from metatrader.adapters.metatrader.metadata_mapper import map_terminal_snapshot
from metatrader.adapters.metatrader.session import (
    _MAX_TIMEOUT_MS,
    MetaTrader5Api,
    MetaTrader5ConnectionError,
    MetaTrader5DependencyError,
    MetaTrader5SessionOwner,
)
from metatrader.adapters.metatrader.session import _shutdown_session as _shutdown_session

if TYPE_CHECKING:
    from metatrader.domain.market_data.terminal_context import (
        InstrumentDescriptor,
        TerminalSnapshot,
    )


def _to_mapping(value: object, field_name: str) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast("Mapping[str, object]", value)
    as_dict = getattr(value, "_asdict", None)
    if callable(as_dict):
        mapped = as_dict()
        if isinstance(mapped, Mapping):
            return cast("Mapping[str, object]", mapped)
    raise MetaTrader5ConnectionError(f"MT5 {field_name} response has an unsupported shape")


class MetaTrader5ObservationAdapter:
    """Read-only adapter over MetaQuotes' process-global MetaTrader5 Python API.

    It attaches to the already-running terminal, captures only allowlisted
    terminal/account/symbol metadata, and always detaches the Python API session.
    No order, position mutation, or trade-execution method is exposed.

    A shared session owner may be injected by the composition boundary so that
    metadata and future market-data adapters use the same lifecycle policy.
    """

    def __init__(
        self,
        terminal_path: str | None = None,
        timeout_seconds: float = 15.0,
        api: MetaTrader5Api | None = None,
        session_owner: MetaTrader5SessionOwner | None = None,
    ) -> None:
        if session_owner is not None:
            if terminal_path is not None or timeout_seconds != 15.0:
                raise ValueError(
                    "terminal_path and timeout_seconds must be configured on session_owner"
                )
            self._timeout_ms = session_owner.timeout_ms
            self._session_owner = session_owner
        else:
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
            self._timeout_ms = timeout_ms
            self._session_owner = MetaTrader5SessionOwner(terminal_path, timeout_ms)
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

    def capture_snapshot(self) -> TerminalSnapshot:
        api = self._load_api()
        with self._session_owner.session(api) as session:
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
