# ADR: MT5 Session Ownership and Observation Boundaries

**Status:** IMPLEMENTED IN PART — shared session ownership is implemented and CI-verified; market-data and visual adapters remain unimplemented; live MT5 acceptance is pending.
**Baseline commit:** `6ad12fbd092d72ba06d433820bc519a3c7d4093a`.
**Related plan:** `docs/reviews/vision_market_observation_transfer_plan.md`.
**Product requirements:** `docs/PRODUCT_CAPABILITIES_NOTEBOOK.md` and `docs/product/market_data_requirements.md`.

## Context verified in the destination

The lifecycle boundary is now implemented in `src/metatrader/adapters/metatrader/session.py`:

- `MetaTrader5SessionOwner` owns the process-global lock and spans initialization, caller API operations, and shutdown.
- The owner receives terminal path and bounded timeout as explicit configuration.
- The owner exposes an injectable session context so separately composed adapters can share the same lifecycle policy.
- `MetaTrader5ObservationAdapter` delegates its session lifecycle to this owner; its metadata mapping and read-only public port remain unchanged.
- The current `MetaTrader5Api` protocol still has no history, tick, or quote methods.
- No order or position mutation methods were added.

The new session tests exercise initialization failure, non-boolean initialization results, last-error failure, shutdown failure, primary-exception preservation, BaseException cleanup, lock release, and serialization across distinct owner instances. The metadata adapter tests also verify explicit owner injection and reject conflicting adapter-level lifecycle configuration.

The current application port `TerminalObservationPort` is deliberately metadata-only. It should remain so.

The current `OHLCBar.timestamp` in `domain/analysis/pivots.py` is a completed bar close timestamp. It is not a suitable direct container for an MT5 rate row whose timestamp identifies the bar open.

## Decision 1 — one explicit session owner, injected into MT5 API adapters

Do not add `copy_rates_*` or `copy_ticks_*` calls by duplicating the current `_session` context manager.

Before adding a market-data adapter, extract the lifecycle boundary into one explicit, injectable session owner in the MT5 adapter/infrastructure layer. That owner is responsible for:

1. Loading or receiving the official MT5 API module.
2. Holding the process-global lock for the entire initialized session.
3. Calling `initialize` exactly once per acquired session.
4. Calling `shutdown` exactly once after successful initialization, including exceptional exits.
5. Preserving the primary query exception if shutdown also fails, while retaining cleanup failure as diagnostic context.
6. Applying the same terminal path and timeout policy for every API adapter using that owner.

The existing metadata adapter must be migrated to use this owner without changing its public read-only behavior. The future history/tick adapter must receive the same owner through explicit composition/injection; it must not create another owner or lock.

Do not use a hidden global service locator or an untested module-level singleton to share the owner. The composition boundary must be explicit. If the repository has no composition root, identify and add the smallest appropriate composition point rather than allowing adapters to silently create unrelated sessions.

A session must not be shared concurrently across threads outside its lock-protected context. API calls must not escape the context manager.

## Decision 2 — keep separate ports and adapters

- Keep `TerminalObservationPort` and `MetaTrader5ObservationAdapter` responsible for metadata.
- Add a dedicated application market-data port only after request/response semantics are specified.
- Add a dedicated market-data adapter that uses the injected session owner.
- Keep visual capture on a separate read-only application port and Windows infrastructure adapter. It must not import or call the MetaTrader5 Python API.
- Keep `OHLCBar` and `ConfirmedPivotDetector` as the existing analysis types; do not introduce a second analysis OHLC or pivot detector.

## Decision 3 — preserve MT5 bar source semantics before domain conversion

The transport/application observation for an MT5 rate row must preserve at least:

- Exact broker symbol and requested timeframe.
- Source bar-open timestamp as UTC.
- Retrieval/observation timestamp as UTC.
- OHLC source values with deterministic decimal conversion and documented precision provenance.
- Tick volume, real volume, and spread as separate source fields.
- Whether the row is provisional/current or confirmed completed, with the evidence/rule used.
- Requested range, returned range, count, and any known terminal history limitation.
- Quality findings for duplicates, regressions, gaps, malformed values, and truncation.

Do not calculate a close timestamp by adding a fixed timeframe duration. It is not generally valid for monthly/calendar periods, broker sessions, DST transitions, weekends, holidays, or session gaps. Until a defensible close instant and completion state are known, do not convert the row to the existing completed-bar `OHLCBar` used by pivot detection.

The conversion contract must be tested separately from retrieval. Tests must include irregular sessions, monthly periods, DST boundaries, current provisional bar, and gaps. If a valid close instant cannot be determined from the available source/session evidence, preserve the open-time observation and mark close time/completion unknown.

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

1. Confirm the smallest explicit composition boundary for the shared session owner.
2. Specify the market-data request/response contract and open-time/completion semantics.
3. Specify the visual capture result contract and supported Windows identity/geometry mechanism.
4. Implement tests with the contracts before implementing platform/API calls.
5. Run the full locked CI matrix and live Windows/MT5 acceptance.

If any of these contracts cannot be supported by the current environment, stop and document the limitation. Do not work around it by duplicating lifecycle code, guessing timestamps, trusting title text, or claiming capability from mocked tests.


## Implementation and CI evidence

- Shared lifecycle implementation: `src/metatrader/adapters/metatrader/session.py`.
- Metadata adapter migration: `src/metatrader/adapters/metatrader/python_api.py`.
- New lifecycle tests: `tests/unit/test_metatrader_session.py`; adapter injection tests: `tests/unit/test_metatrader_python_api.py`.
- Verified code commit: `e26587f9b82f672edfaaf0899b56e4c36e70ebb6`.
- Windows CI passed on Python 3.13, 3.14, and 3.15.
- Each matrix run reported 179 passed, 1 skipped, 100% statement coverage, and 100% branch coverage (454 statements, 180 branches).
- The skipped test is the existing live-terminal integration test, gated by `MT5_LIVE_TEST=1`; no live MT5 connection or visual capture is claimed by this CI result.
