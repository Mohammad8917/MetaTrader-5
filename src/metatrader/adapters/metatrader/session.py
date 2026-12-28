from __future__ import annotations

from contextlib import contextmanager
from threading import Lock
from typing import TYPE_CHECKING, Protocol, TypeVar

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence


_PROCESS_LOCK = Lock()
_MAX_TIMEOUT_MS = 2_147_483_647


class MetaTrader5DependencyError(RuntimeError):
    """Raised when the optional MetaTrader5 Python package is unavailable."""


class MetaTrader5ConnectionError(RuntimeError):
    """Raised when the local terminal cannot provide a valid observation."""


class MetaTrader5SessionApi(Protocol):
    """Lifecycle surface required to acquire and release the process-global API."""

    def initialize(self, *args: object, **kwargs: object) -> bool: ...

    def shutdown(self) -> None: ...

    def last_error(self) -> object: ...


class MetaTrader5Api(MetaTrader5SessionApi, Protocol):
    """Read-only metadata surface required from the official MetaTrader5 module."""

    def terminal_info(self) -> object | None: ...

    def account_info(self) -> object | None: ...

    def symbols_get(self) -> Sequence[object] | None: ...


_ApiT = TypeVar("_ApiT", bound=MetaTrader5SessionApi)


def last_error_message(api: MetaTrader5SessionApi) -> str:
    try:
        return str(api.last_error())
    except Exception:
        return "unavailable"


def _shutdown_session(api: MetaTrader5SessionApi, primary_error: BaseException | None) -> None:
    try:
        api.shutdown()
    except Exception as exc:
        if primary_error is None:
            raise MetaTrader5ConnectionError("MT5 shutdown failed") from exc
        primary_error.add_note("MT5 shutdown also failed while another error was active")


class MetaTrader5SessionOwner:
    """Serializes the process-global MT5 API lifecycle for all injected adapters.

    The lock spans initialization, every API operation performed by the caller,
    and shutdown. Adapters must share this owner (or at minimum its process lock)
    and must never retain the yielded API beyond the context-manager scope.
    """

    __slots__ = ("_terminal_path", "_timeout_ms")

    def __init__(self, terminal_path: str | None = None, timeout_ms: int = 15_000) -> None:
        if terminal_path is not None:
            if not isinstance(terminal_path, str) or not terminal_path.strip():
                raise ValueError("terminal_path must be non-empty text when supplied")
            terminal_path = terminal_path.strip()
        if (
            not isinstance(timeout_ms, int)
            or isinstance(timeout_ms, bool)
            or timeout_ms < 1
            or timeout_ms > _MAX_TIMEOUT_MS
        ):
            raise ValueError("timeout_ms must be an integer within the supported MT5 range")
        self._terminal_path = terminal_path
        self._timeout_ms = timeout_ms

    @property
    def terminal_path(self) -> str | None:
        """Return the normalized terminal executable path, if explicitly configured."""
        return self._terminal_path

    @property
    def timeout_ms(self) -> int:
        """Return the bounded MT5 initialization timeout in milliseconds."""
        return self._timeout_ms

    @contextmanager
    def session(self, api: _ApiT) -> Iterator[_ApiT]:
        """Acquire the global API lifecycle and release it on every exit path."""
        with _PROCESS_LOCK:
            args = (self._terminal_path,) if self._terminal_path is not None else ()
            try:
                initialized = api.initialize(*args, timeout=self._timeout_ms)
            except Exception as exc:
                raise MetaTrader5ConnectionError("MT5 initialize raised an exception") from exc
            if initialized is not True:
                raise MetaTrader5ConnectionError(
                    f"MT5 initialize failed: {last_error_message(api)}"
                )
            primary_error: BaseException | None = None
            try:
                yield api
            except BaseException as exc:
                primary_error = exc
                raise
            finally:
                _shutdown_session(api, primary_error)
