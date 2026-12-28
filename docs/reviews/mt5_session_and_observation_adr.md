# ADR: MT5 Session Ownership and Observation Boundaries

**Status:** IMPLEMENTED IN PART — shared session ownership and source-preserving historical-bar observation are implemented and CI-verified; tick/quote and visual adapters remain unimplemented; live MT5 acceptance is pending.
**Baseline commit:** `6ad12fbd092d72ba06d433820bc519a3c7d4093a`.
**Related plan:** `docs/reviews/vision_market_observation_transfer_plan.md`.
**Product requirements:** `docs/PRODUCT_CAPABILITIES_NOTEBOOK.md` and `docs/product/market_data_requirements.md`.

## Context verified in the destination

The lifecycle boundary is now implemented in `src/metatrader/adapters/metatrader/session.py`:

- `MetaTrader5SessionOwner` owns the process-global lock and spans initialization, caller API operations, and shutdown.
- The owner receives terminal path and bounded timeout as explicit configuration.
- The owner exposes an injectable session context so separately composed adapters can share the same lifecycle policy.
- `MetaTrader5ObservationAdapter` delegates its session lifecycle to this owner; its metadata mapping and read-only public port remain unchanged.
- The metadata-only `MetaTrader5Api` protocol remains unchanged; a separate `MetaTrader5MarketDataApi` protocol adds only read-only bar-history methods.
- `MetaTrader5MarketDataObservationAdapter` implements the dedicated `MarketDataObservationPort` and requires an injected `MetaTrader5SessionOwner`.
- No tick/quote methods and no order or position mutation methods were added.

The session tests exercise initialization failure, non-boolean initialization results, last-error failure, shutdown failure, primary-exception preservation, BaseException cleanup, lock release, and serialization across distinct owner instances. The metadata adapter tests verify explicit owner injection. Market-data tests exercise source-row parsing, numeric and timestamp validation, current-bar evidence, history-coverage uncertainty, invalid ordering/ranges, error cleanup, and calls constrained to an active session.

The current application port `TerminalObservationPort` is deliberately metadata-only. It should remain so.

The current `OHLCBar.timestamp` in `domain/analysis/pivots.py` is a completed bar close timestamp. It is not a suitable direct container for an MT5 rate row whose timestamp identifies the bar open.

## Decision 1 — one explicit session owner, injected into MT5 API adapters

Do not add `copy_rates_*` or `copy_ticks_*` calls by duplicating the current `_session` context manager.

The lifecycle boundary has been extracted into one explicit, injectable session owner in the MT5 adapter/infrastructure layer. That owner is responsible for:

1. Loading or receiving the official MT5 API module.
2. Holding the process-global lock for the entire initialized session.
3. Calling `initialize` exactly once per acquired session.
4. Calling `shutdown` exactly once after successful initialization, including exceptional exits.
5. Preserving the primary query exception if shutdown also fails, while retaining cleanup failure as diagnostic context.
6. Applying the same terminal path and timeout policy for every API adapter using that owner.

The existing metadata adapter now delegates to this owner without changing its public read-only behavior. The historical-bar adapter requires the same owner through explicit injection; it does not create another owner or lock. Any future tick/quote adapter must follow the same rule.

Do not use a hidden global service locator or an untested module-level singleton to share the owner. For this scope, explicitly injecting the same owner into each adapter is the composition boundary; a broader application composition root can be added when the application bootstrap is established.

A session must not be shared concurrently across threads outside its lock-protected context. API calls must not escape the context manager.

## Decision 2 — keep separate ports and adapters

- Keep `TerminalObservationPort` and `MetaTrader5ObservationAdapter` responsible for metadata; the metadata port remains unchanged.
- The dedicated `MarketDataObservationPort` is implemented for source-preserving historical bars.
- `MetaTrader5MarketDataObservationAdapter` uses the injected shared session owner; future tick/quote acquisition remains a separate extension of this market-data boundary.
- Keep visual capture on a separate read-only application port and Windows infrastructure adapter. It must not import or call the MetaTrader5 Python API.
- Keep `OHLCBar` and `ConfirmedPivotDetector` as the existing analysis types; do not introduce a second analysis OHLC or pivot detector.

## Decision 3 — preserve MT5 bar source semantics before domain conversion

The implemented `MarketDataRequest`, `SourceBarObservation`, and `MarketDataBatch` contract preserves:

- Exact broker symbol and requested timeframe.
- Source bar-open timestamp as UTC.
- Retrieval/observation timestamp as UTC.
- OHLC source values with deterministic decimal conversion and documented precision provenance.
- Tick volume, real volume, and spread as separate source fields.
- Whether the row is provisional/current or unknown, based on the terminal's current bar returned by `copy_rates_from_pos(..., 0, 1)`.
- Requested range, actual first/last returned open times, returned count, and explicit history-coverage state.
- Completion diagnostic when current-bar evidence is unavailable or malformed.
- Rejection of duplicate, regressing, out-of-range, malformed, or OHLC-inconsistent rows; gaps are not synthesized or assigned a guessed calendar meaning.

MT5 rate timestamps are retained as UTC bar-open times. A row earlier than an identified current-bar open is marked closed; a row at that open is provisional. If the current marker is unavailable or malformed, all returned bars remain unknown. This does not create a close timestamp. Do not calculate one by adding a fixed timeframe duration: that is not generally valid for monthly/calendar periods, broker sessions, DST transitions, weekends, holidays, or session gaps. No `SourceBarObservation` is converted to the existing completed-bar `OHLCBar` or passed to pivot detection.

The source observation contract is tested separately from retrieval. The adapter does not infer a close instant or synthesize missing intervals. Prices returned by MT5 as floats are converted using `Decimal(str(value))`; this preserves the source float's shortest decimal representation and does not claim additional source precision or apply undocumented rounding. `history_coverage` remains `UNKNOWN` until completeness or a terminal limit is independently established.

## Decision 4 — visual capture has no MT5 API session dependency

The initial eye capability must be implemented as a Windows-specific adapter behind a dedicated application port. It should:

- Discover candidate top-level windows and validate process ID, executable path, and expected main-window class; title matching is only a secondary consistency check.
- Require exactly one eligible terminal window.
- Reject minimized, invisible, zero-sized, changing, or occluded workspaces.
- Capture the chart workspace and validate the resulting image bytes/dimensions before returning evidence.
- Record process/window identity, capture timestamp, physical pixel rectangle, display/DPI context where available, and image dimensions.
- Report symbol/timeframe as unknown unless a separately tested source establishes them. A window title alone must not be treated as authoritative chart identity.
- Never click, type, switch charts, place orders, or alter terminal state during this read-only phase.

The visual adapter may use the existing optional desktop dependencies, but package presence is not acceptance evidence. Exact Windows behavior and DPI/window APIs must be tested on the supported environment.

## Required tests before runtime acceptance

### Shared session owner

- Concurrent attempts through metadata and market-data adapters serialize; there is never more than one active MT5 session.
- The lock remains held through all API calls and shutdown.
- Failed initialization does not call shutdown.
- Successful initialization always attempts exactly one shutdown.
- Query failure remains the primary exception when shutdown also fails.
- Shutdown failure after an otherwise successful query is surfaced.
- Terminal path and timeout are identical across adapters sharing the owner.
- An adapter cannot call the API outside an active owner session.

### Market data

- UTC source open times and retrieval times remain distinct.
- Current/provisional bars are not passed as completed bars.
- Duplicate, regressing, missing, truncated, and malformed rows remain visible as quality findings.
- Tick volume, real volume, and spread remain distinct.
- Decimal conversion is deterministic and does not rely on a float's display rounding as undocumented truth.
- Symbol suffixes are preserved exactly; no alias guessing or cross-symbol leakage.
- History limitations and actual returned range are exposed.

### Visual observation

- Wrong executable, wrong process, wrong class, multiple candidates, and title-only false matches are rejected.
- Minimized, hidden, occluded, zero-sized, and geometry-changing windows are rejected.
- Capture image encoding and dimensions are validated.
- DPI scaling and multi-monitor coordinates are tested.
- No UI mutation occurs during capture.
- Live acceptance records a real MT5 window and a human-reviewable screenshot artifact.

## Blocking items and stop rules

1. Define and implement tick/quote observation with source-specific fields, ordering, and quality semantics.
2. Define and implement the visual capture result contract and Windows identity/geometry validation.
3. Establish history completeness, terminal Max Bars limits, pagination, and deterministic reconciliation.
4. Run live Windows/MT5 acceptance for metadata and historical bars; add live visual acceptance only after the eye adapter exists.

If any of these contracts cannot be supported by the current environment, stop and document the limitation. Do not work around it by duplicating lifecycle code, guessing timestamps, trusting title text, or claiming capability from mocked tests.


## Implementation and CI evidence

- Shared lifecycle implementation: `src/metatrader/adapters/metatrader/session.py`.
- Metadata adapter migration: `src/metatrader/adapters/metatrader/python_api.py`.
- Source-preserving bar model: `src/metatrader/domain/market_data/rates.py`.
- Application port: `src/metatrader/application/ports/market_data_observation.py`.
- Read-only MT5 history adapter: `src/metatrader/adapters/metatrader/market_data.py`.
- Tests: `tests/unit/test_metatrader_session.py`, `tests/unit/test_metatrader_python_api.py`, `tests/unit/test_market_data_rates.py`, and `tests/unit/test_metatrader_market_data.py`.
- Verified code commit before documentation-only updates: `27acbe4b8726a5168f2d4090870afde78de35a1e`.
- Windows CI passed on Python 3.13, 3.14, and 3.15: **330 passed, 1 skipped** per matrix job.
- Each matrix run reported **100% statement and 100% branch coverage** (778 statements, 316 branches).
- The skipped test is the live-terminal integration test gated by `MT5_LIVE_TEST=1`. No real terminal connection, broker history completeness, tick/quote acquisition, or visual capture is claimed by this CI result.
