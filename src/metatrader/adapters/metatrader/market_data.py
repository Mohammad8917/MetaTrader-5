from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from numbers import Integral, Real
from typing import TYPE_CHECKING, Protocol, cast

from metatrader.adapters.metatrader.session import (
    MetaTrader5ConnectionError,
    MetaTrader5SessionApi,
    MetaTrader5SessionOwner,
    last_error_message,
)
from metatrader.domain.market_data.rates import (
    BarCompletion,
    CompletionEvidence,
    HistoryCoverage,
    MarketDataBatch,
    MarketDataRequest,
    SourceBarObservation,
)


class MetaTrader5MarketDataApi(MetaTrader5SessionApi, Protocol):
    """Read-only MT5 API surface required for historical bar observations."""

    def copy_rates_range(
        self,
        symbol: str,
        timeframe: int,
        date_from: datetime,
        date_to: datetime,
    ) -> object | None: ...

    def copy_rates_from_pos(
        self,
        symbol: str,
        timeframe: int,
        start_pos: int,
        count: int,
    ) -> object | None: ...


class MetaTrader5MarketDataError(MetaTrader5ConnectionError):
    """Raised when MT5 returns unusable historical bar data."""


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _materialize_rows(raw: object, source_name: str) -> tuple[object, ...]:
    if raw is None:
        raise MetaTrader5MarketDataError(f"{source_name} returned None")
    if isinstance(raw, (str, bytes, bytearray, Mapping)):
        raise MetaTrader5MarketDataError(f"{source_name} returned an unsupported container")
    if not isinstance(raw, Iterable):
        raise MetaTrader5MarketDataError(f"{source_name} response is not iterable")
    return tuple(cast("Iterable[object]", raw))


def _read_row_field(row: object, field_name: str) -> object:
    if isinstance(row, Mapping):
        try:
            return row[field_name]
        except KeyError as exc:
            raise MetaTrader5MarketDataError(
                f"MT5 rate row is missing field {field_name!r}"
            ) from exc
    getter = getattr(row, "__getitem__", None)
    if not callable(getter):
        raise MetaTrader5MarketDataError("MT5 rate row does not support named fields")
    try:
        return cast("object", getter(field_name))
    except (KeyError, IndexError, TypeError) as exc:
        raise MetaTrader5MarketDataError(f"MT5 rate row is missing field {field_name!r}") from exc


def _parse_epoch_seconds(value: object, field_name: str) -> datetime:
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise MetaTrader5MarketDataError(f"MT5 {field_name} must be an integer UTC epoch")
    try:
        return datetime.fromtimestamp(int(value), UTC)
    except (OverflowError, OSError, ValueError) as exc:
        raise MetaTrader5MarketDataError(
            f"MT5 {field_name} is outside the supported range"
        ) from exc


def _parse_price(value: object, field_name: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (Real, Decimal)):
        raise MetaTrader5MarketDataError(f"MT5 {field_name} must be a real numeric value")
    try:
        # MT5 transports prices as floats; this preserves their shortest decimal
        # representation without claiming precision beyond the source API.
        price = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise MetaTrader5MarketDataError(
            f"MT5 {field_name} cannot be converted to Decimal"
        ) from exc
    if not price.is_finite():
        raise MetaTrader5MarketDataError(f"MT5 {field_name} must be finite")
    return price


def _parse_nonnegative_integer(value: object, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise MetaTrader5MarketDataError(f"MT5 {field_name} must be an integer")
    result = int(value)
    if result < 0:
        raise MetaTrader5MarketDataError(f"MT5 {field_name} must be non-negative")
    return result


def _parse_rate_row(
    row: object,
) -> tuple[datetime, Decimal, Decimal, Decimal, Decimal, int, int, int]:
    return (
        _parse_epoch_seconds(_read_row_field(row, "time"), "bar time"),
        _parse_price(_read_row_field(row, "open"), "open"),
        _parse_price(_read_row_field(row, "high"), "high"),
        _parse_price(_read_row_field(row, "low"), "low"),
        _parse_price(_read_row_field(row, "close"), "close"),
        _parse_nonnegative_integer(_read_row_field(row, "tick_volume"), "tick_volume"),
        _parse_nonnegative_integer(_read_row_field(row, "spread"), "spread"),
        _parse_nonnegative_integer(_read_row_field(row, "real_volume"), "real_volume"),
    )


def _identify_current_bar(
    raw: object | None,
    retrieved_at: datetime,
    query_error: str | None = None,
) -> tuple[CompletionEvidence, datetime | None, str | None]:
    if query_error is not None:
        return CompletionEvidence.UNAVAILABLE, None, query_error
    if raw is None:
        return CompletionEvidence.UNAVAILABLE, None, "copy_rates_from_pos returned None"
    try:
        rows = _materialize_rows(raw, "copy_rates_from_pos")
        if not rows:
            return CompletionEvidence.UNAVAILABLE, None, "copy_rates_from_pos returned no rows"
        if len(rows) != 1:
            return (
                CompletionEvidence.MALFORMED,
                None,
                f"copy_rates_from_pos returned {len(rows)} rows; expected exactly one",
            )
        current_open = _parse_epoch_seconds(_read_row_field(rows[0], "time"), "current bar time")
    except MetaTrader5MarketDataError as exc:
        return CompletionEvidence.MALFORMED, None, str(exc)
    if current_open > retrieved_at:
        return (
            CompletionEvidence.MALFORMED,
            None,
            "current bar open time is later than the retrieval timestamp",
        )
    return CompletionEvidence.IDENTIFIED, current_open, None


class MetaTrader5MarketDataObservationAdapter:
    """Read-only bar-history adapter sharing the terminal's injected session owner.

    MT5 bar timestamps are preserved as UTC open times. The current bar is
    identified through index zero; no fixed-duration close timestamp is inferred.
    """

    def __init__(
        self,
        api: MetaTrader5MarketDataApi,
        session_owner: MetaTrader5SessionOwner,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        if api is None:
            raise TypeError("api must be supplied")
        if not isinstance(session_owner, MetaTrader5SessionOwner):
            raise TypeError("session_owner must be a MetaTrader5SessionOwner")
        if not callable(clock):
            raise TypeError("clock must be callable")
        self._api = api
        self._session_owner = session_owner
        self._clock = clock

    def observe_bars(self, request: MarketDataRequest) -> MarketDataBatch:
        if not isinstance(request, MarketDataRequest):
            raise TypeError("request must be a MarketDataRequest")
        timeframe_name = f"TIMEFRAME_{request.timeframe.value}"
        timeframe_value = getattr(self._api, timeframe_name, None)
        if isinstance(timeframe_value, bool) or not isinstance(timeframe_value, Integral):
            raise MetaTrader5MarketDataError(
                f"MT5 timeframe constant {timeframe_name} is unavailable"
            )

        with self._session_owner.session(self._api) as api:
            try:
                raw_rates = api.copy_rates_range(
                    request.symbol,
                    int(timeframe_value),
                    request.from_utc,
                    request.to_utc,
                )
            except Exception as exc:
                raise MetaTrader5MarketDataError(
                    "MT5 copy_rates_range raised an exception"
                ) from exc
            if raw_rates is None:
                raise MetaTrader5MarketDataError(
                    f"MT5 copy_rates_range failed: {last_error_message(api)}"
                )
            rows = _materialize_rows(raw_rates, "copy_rates_range")
            parsed_rates = tuple(_parse_rate_row(row) for row in rows)

            current_query_error: str | None = None
            try:
                current_raw = api.copy_rates_from_pos(
                    request.symbol,
                    int(timeframe_value),
                    0,
                    1,
                )
            except Exception as exc:
                current_raw = None
                current_query_error = f"copy_rates_from_pos raised: {exc}"
            else:
                if current_raw is None:
                    current_query_error = (
                        f"copy_rates_from_pos returned None: {last_error_message(api)}"
                    )

            try:
                retrieved_at = self._clock()
            except Exception as exc:
                raise MetaTrader5MarketDataError("market data clock failed") from exc
            if not isinstance(retrieved_at, datetime):
                raise MetaTrader5MarketDataError("market data clock must return a datetime")
            if retrieved_at.tzinfo is None or retrieved_at.utcoffset() is None:
                raise MetaTrader5MarketDataError("market data clock must return an aware datetime")
            retrieved_at = retrieved_at.astimezone(UTC)

            evidence, current_open, completion_diagnostic = _identify_current_bar(
                current_raw,
                retrieved_at,
                current_query_error,
            )
            if current_open is not None and any(rate[0] > current_open for rate in parsed_rates):
                evidence = CompletionEvidence.MALFORMED
                current_open = None
                completion_diagnostic = "history contains a bar later than the current bar marker"

            try:
                bars: list[SourceBarObservation] = []
                for rate in parsed_rates:
                    open_time, open_price, high, low, close, tick_volume, spread, real_volume = rate
                    if current_open is None:
                        completion = BarCompletion.UNKNOWN
                    elif open_time < current_open:
                        completion = BarCompletion.CLOSED
                    else:
                        completion = BarCompletion.PROVISIONAL
                    bars.append(
                        SourceBarObservation(
                            symbol=request.symbol,
                            timeframe=request.timeframe,
                            open_time_utc=open_time,
                            open=open_price,
                            high=high,
                            low=low,
                            close=close,
                            tick_volume=tick_volume,
                            spread_points=spread,
                            real_volume=real_volume,
                            completion=completion,
                            retrieved_at_utc=retrieved_at,
                        )
                    )

                return MarketDataBatch(
                    request=request,
                    bars=tuple(bars),
                    retrieved_at_utc=retrieved_at,
                    completion_evidence=evidence,
                    current_bar_open_time_utc=current_open,
                    history_coverage=HistoryCoverage.UNKNOWN,
                    completion_diagnostic=completion_diagnostic,
                )
            except (TypeError, ValueError) as exc:
                raise MetaTrader5MarketDataError(
                    "MT5 rate response violates the market data observation contract"
                ) from exc
