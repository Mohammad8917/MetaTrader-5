# Historical Tick Retrieval Contract

**Status:** Approved implementation contract — code and unit tests added; verification pending  
**Module:** `mt5/market_data/tick_history.py`  
**Contract version:** 1.00  
**Scope:** Historical tick retrieval from the connected MetaTrader 5 terminal  
**Compatibility:** Python 3.13.17+

## 1. Sole responsibility

`tick_history.py` owns the orchestration of historical tick requests to the already-connected MetaTrader 5 terminal and returns canonical `Tick` values.

It does not own terminal lifecycle, raw-record conversion, canonical data models, general timestamp utilities, candle retrieval, persistence, or market analysis.

This is a new, independent responsibility. It MUST NOT expand the responsibilities of the frozen first-20 implementation files.

## 2. Explicit responsibility boundaries

| Component | Sole responsibility | Interaction with this module |
|---|---|---|
| `mt5/connection/client.py` | MT5 terminal lifecycle and allowlisted read-only API calls | Injected dependency; called through its public `call()` interface |
| `mt5/market_data/tick_history.py` | Validate a tick-history request, select the appropriate MT5 history operation, orchestrate retrieval, and return converted ticks | This module |
| `mt5/market_data/ticks.py` | Convert raw MT5 tick records into canonical `Tick` objects | Conversion delegated here |
| `core/contracts.py` | Define and validate the canonical `Tick` value object | Output type reused; never redefined |
| `mt5/market_data/timeutil.py` | Convert timestamps to/from UTC | UTC normalization delegated here |
| `mt5/market_data/history.py` | Historical candle retrieval only | Separate sibling; no imports or delegation for tick retrieval |

No existing file receives additional responsibilities as a result of this contract.

## 3. Public request contract

The module MUST expose one cohesive request type, `TickHistoryRequest`, and one public retrieval operation, `fetch_ticks(request)`.

The request MUST specify:

- `symbol`: non-empty broker-visible MT5 symbol name.
- `mode`: exactly one of `from` or `range`.
- `start`: timezone-aware datetime identifying the UTC start of the request.
- `count`: positive integer, required only for `from` mode.
- `end`: timezone-aware datetime, required only for `range` mode and strictly later than `start`.
- `flags`: explicit supported MT5 tick-copy flag; booleans and unsupported values MUST be rejected.

Mode constraints are mutually exclusive:

| Mode | MT5 operation | Required parameters |
|---|---|---|
| `from` | `copy_ticks_from(symbol, start, count, flags)` | `symbol`, `start`, `count`, `flags` |
| `range` | `copy_ticks_range(symbol, start, end, flags)` | `symbol`, `start`, `end`, `flags` |

The implementation MUST NOT silently infer a mode, invent a default date range, or silently change the requested symbol, count, dates, or flags.

All datetimes MUST be timezone-aware and normalized to UTC using the existing time utility. Naive datetimes MUST be rejected.

## 4. Public service contract

The implementation MUST expose a narrowly scoped service that receives an existing `MT5Client` dependency. It MUST NOT initialize, reconnect, shut down, or independently import/use the MetaTrader5 package.

Conceptual interface:

```python
class TickHistoryService:
    def __init__(self, client: MT5Client) -> None: ...

    def fetch_ticks(
        self,
        request: TickHistoryRequest,
    ) -> tuple[Tick, ...]: ...
```

The exact implementation may refine internal names, but MUST preserve the behavioral contract and public responsibility boundary.

## 5. Retrieval and conversion rules

1. Use only the injected `MT5Client.call()` interface.
2. Use `copy_ticks_from` for `from` requests and `copy_ticks_range` for `range` requests.
3. Pass the caller's explicit MT5 tick-copy flag unchanged after request validation.
The supported official flag values are `COPY_TICKS_ALL=0`, `COPY_TICKS_INFO=1`, and `COPY_TICKS_TRADE=2`; the request API may expose these as named enum members while forwarding the same numeric value.
4. Pass raw records to `ticks_from_mt5()`; do not implement field mapping or timestamp conversion locally.
5. Return an immutable tuple of canonical `Tick` objects.
6. Preserve the order returned by MT5. Do not silently sort, deduplicate, interpolate, synthesize, or drop records.
7. Preserve millisecond precision through the existing tick converter when MT5 provides `time_msc`.
8. An empty MT5 result MUST produce an empty tuple, not fabricated data and not a success claim that data was returned.
9. A result containing fewer records than requested MUST be returned as received. The module MUST NOT fabricate missing ticks or claim that the requested count was fulfilled.
10. No external market-data source, cache, database, or fallback feed may be consulted.

## 6. Error contract

The implementation MUST preserve explicit failure semantics:

- Invalid request parameters: `ValueError` or the project's existing typed validation error, consistently documented.
- Disconnected or unavailable terminal: propagate `MT5UnavailableError`.
- MT5 operation failure: propagate `MT5OperationError`.
- Malformed raw tick records or invalid canonical values: propagate `DataValidationError`.
- Empty result: return `()`; it is not converted into fabricated success or an exception solely because it is empty.

Exceptions MUST NOT be swallowed, converted into empty results, or reported as successful retrieval.

## 7. Prohibited responsibilities

`tick_history.py` MUST NOT:

- Define or duplicate `Tick`, `Candle`, timeframe, or symbol metadata models.
- Convert raw MT5 tick fields itself.
- Reimplement UTC conversion or millisecond timestamp handling.
- Modify or extend `MT5Client`, `ticks.py`, `timeutil.py`, `validator.py`, or any other frozen first-20 implementation file.
- Retrieve candles or call candle history operations.
- Establish or manage an MT5 connection or retry/reconnect policy.
- Store, cache, persist, aggregate, resample, filter, sort, or deduplicate ticks.
- Perform indicators, technical analysis, signal generation, or trading operations.
- Access external market-data providers or synthesize missing data.

## 8. Required tests before implementation acceptance

The new module MUST have dedicated tests covering at least:

- Correct dispatch to `copy_ticks_from` and `copy_ticks_range`.
- Exact forwarding of symbol, UTC dates, count, and flags.
- Rejection of empty symbols, invalid modes, boolean/non-positive counts, unsupported flags, naive datetimes, invalid ranges, and conflicting mode parameters.
- Empty results and results shorter than the requested count.
- Conversion delegated to `ticks_from_mt5()`; no duplicate conversion logic.
- Preservation of MT5 record order and millisecond timestamps.
- Propagation of `MT5UnavailableError`, `MT5OperationError`, and `DataValidationError`.
- No direct MetaTrader5 import, initialization, shutdown, reconnect, storage, external provider, or trading API usage.
- No changes to the frozen first-20 implementation files.

Tests MUST use controlled fakes/mocks for deterministic unit coverage and a separate Windows live-terminal smoke test for operational evidence. Mocked tests MUST NOT be represented as proof of live broker integration.

## 9. Dependency direction

```text
TickHistoryService
    ├── injected MT5Client.call()
    ├── ticks_from_mt5()
    │      └── Tick contract
    └── existing UTC time utility

probe_tick_history.py (diagnostic consumer, if later approved)
    └── TickHistoryService
```

No reverse dependency from existing shared modules to `tick_history.py` is permitted.

## 10. Repository and phase-gate rules

- This contract governs the implementation in `tick_history.py` and its dedicated unit tests.
- The implementation remains a separate addition outside the frozen first-20 files.
- The frozen first-20 files remain unchanged unless separately authorized.
- README tree, test mapping, and phase documentation MUST be updated through a separately reviewed documentation change when implementation is approved.
- Code and mock tests do not constitute live MT5 verification or Phase 1 acceptance; those remain separate evidence gates.
