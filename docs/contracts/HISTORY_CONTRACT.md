# Historical Candle Retrieval Contract

**Status:** Approved implementation contract — code and unit tests added; verification pending  
**Module:** `mt5/market_data/history.py`  
**Contract version:** 1.00  
**Scope:** Historical candle/rate retrieval from the connected MetaTrader 5 terminal  
**Compatibility:** Python 3.13.17+

## 1. Sole responsibility

`history.py` owns the orchestration of historical candle requests against the already-connected MT5 terminal and returns canonical `Candle` values.

It does not own MT5 lifecycle, raw-rate conversion, candle validation logic, timeframe definitions, timestamp conversion, persistence, tick retrieval, or analysis.

## 2. Exact boundary with tick history

| Concern | `history.py` | `tick_history.py` |
|---|---|---|
| Data type | Candle / OHLCV rate | Tick / bid-ask-last-volume event |
| MT5 API family | `copy_rates_from`, `copy_rates_from_pos`, `copy_rates_range` | `copy_ticks_from`, `copy_ticks_range` |
| Raw converter | `candles_from_mt5()` | `ticks_from_mt5()` |
| Canonical model | `Candle` | `Tick` |
| Sequence validator | `validate_candles()` | No candle validator; preserve MT5 order |
| Public purpose | Retrieve candle history | Retrieve tick history |

The two modules are peers. Neither imports, calls, wraps, or delegates to the other. Neither exposes a mixed candle/tick API.

## 3. Dependencies and unchanged ownership

- Inject an existing `MT5Client`; call MT5 only through its public `call()` method.
- Use `candles_from_mt5()` from `mt5/market_data/candles.py` for raw-record conversion.
- Use `validate_candles()` from `mt5/market_data/validator.py` for non-empty canonical candle sequences.
- Use `Timeframe` / `normalize_timeframe()` from `timeframes.py`.
- Use `to_utc()` from `timeutil.py` for aware datetime inputs.
- Reuse `Candle` from `core/contracts.py` and existing exceptions from `core/errors.py`.

No existing module gains responsibility or requires modification for this contract.

## 4. Request modes

The public request MUST select exactly one mode:

| Mode | MT5 operation | Required parameters |
|---|---|---|
| `from` | `copy_rates_from(symbol, timeframe, date_from, count)` | symbol, timeframe, aware start datetime, positive count |
| `from_pos` | `copy_rates_from_pos(symbol, timeframe, start_pos, count)` | symbol, timeframe, non-negative start position, positive count |
| `range` | `copy_rates_range(symbol, timeframe, date_from, date_to)` | symbol, timeframe, aware start and end datetimes; end strictly later |

No implicit mode selection, invented date, silent count adjustment, or silent symbol/timeframe substitution is allowed.

Datetime-based modes MUST reject naive datetimes and normalize aware values to UTC through `to_utc()`. Timeframe values MUST be normalized through the existing timeframe utility. After normalization, the service MUST translate the canonical `Timeframe` member to the corresponding fixed numeric identifier required by the official MT5 Python `copy_rates_*` API. This API-boundary mapping belongs only in `history.py`; `timeframes.py` remains unchanged.

## 5. Public service shape

The implementation MUST expose one request type and one retrieval service. The conceptual service interface is:

```python
class HistoryService:
    def __init__(self, client: MT5Client) -> None: ...

    def fetch_candles(
        self,
        request: CandleHistoryRequest,
    ) -> tuple[Candle, ...]: ...
```

Names may be refined during implementation, but the single-responsibility boundary and behavior are mandatory.

## 6. Retrieval and result rules

1. Dispatch only to the API operation selected by the request mode.
2. Use only the injected client's `call()`; do not import the MetaTrader5 package.
3. Delegate all raw rate conversion to `candles_from_mt5()`.
4. For a non-empty converted sequence, delegate structural and chronological validation to `validate_candles()`.
5. Return an immutable tuple of canonical `Candle` objects.
6. Empty MT5 result sequences return `()`; do not call the non-empty candle validator on an empty sequence.
7. If fewer candles are returned than requested, return only those actually received. Never synthesize missing bars or claim the requested count was fulfilled.
8. Do not silently sort, deduplicate, fill gaps, resample, or alter OHLCV values.
9. Do not use external data, storage, caches, or fallback sources.

## 7. Error behavior

- Invalid request: `ValueError` or the project's existing typed validation error, consistently documented.
- Unavailable/disconnected terminal: propagate `MT5UnavailableError`.
- MT5 operation failure: propagate `MT5OperationError`.
- Invalid raw records or canonical candles: propagate `DataValidationError`.
- Empty sequence: return `()`; do not convert it to fabricated success or hide MT5 operation failures.

Exceptions MUST NOT be swallowed or converted into empty results.

## 8. Prohibited responsibilities

`history.py` MUST NOT:

- Retrieve ticks or call `copy_ticks_*`.
- Define Candle, Tick, Timeframe, or symbol metadata models.
- Convert raw MT5 rate fields itself.
- Reimplement candle validation, timeframe normalization, or UTC conversion.
- Initialize, reconnect, or shut down MT5.
- Modify `client.py`, `candles.py`, `validator.py`, `timeframes.py`, `timeutil.py`, or any frozen first-20 file.
- Persist, cache, aggregate, resample, or synthesize data.
- Perform indicators, technical analysis, signal generation, or trading operations.
- Access external market-data providers.

## 9. Required tests before implementation acceptance

Tests MUST cover:

- Correct dispatch for all three MT5 rates operations.
- Exact forwarding of symbol, normalized timeframe, dates, start position, and count.
- Invalid symbol, timeframe, mode, count, position, naive datetime, and reversed/equal date range.
- Empty and shorter-than-requested responses.
- Delegation to `candles_from_mt5()` and `validate_candles()`; no duplicated conversion/validation.
- Chronological-order and malformed-record failures.
- Propagation of MT5 availability, operation, and data-validation errors.
- No direct MetaTrader5 import, lifecycle calls, tick API, storage, external provider, or trading API usage.
- No changes to frozen first-20 implementation files.

Unit tests MUST use deterministic fakes/mocks. A separate Windows live-terminal test is required for operational evidence; mocked tests are not proof of broker integration.

## 10. Phase gate

This contract governs the implementation in `history.py` and its dedicated unit tests. Test execution, measured coverage, live-terminal evidence, and formal phase acceptance remain separate verification gates.
