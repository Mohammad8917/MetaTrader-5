# Controlled Vision and Market Observation Transfer

**Status:** IN_PROGRESS — shared MT5 session lifecycle implemented and CI-verified; market-data and visual runtime capabilities remain unimplemented; no live MT5 acceptance is claimed.
**Baseline:** `main` at `6ad12fbd092d72ba06d433820bc519a3c7d4093a`.
**Product authority:** `docs/PRODUCT_CAPABILITIES_NOTEBOOK.md` (27 sections).
**Data contract authority:** `docs/product/market_data_requirements.md`.

## 1. Scope

This workstream covers two distinct observation capabilities:

- **Visual observation (the eye):** identify the actual MT5 terminal window, validate process/window identity, capture the chart workspace, and report capture geometry and validity/occlusion state.
- **Market observation (the ear):** acquire historical bars and, where supported, ticks/quotes through the official local MT5 API, preserving source identity, source time, observation time, quality, and provenance.

This workstream does not implement OCR, chart interpretation, market analysis, drawing, order entry, or trade execution. Those remain blocked until the relevant observation capabilities have independent acceptance evidence.

## 2. Existing ownership — reuse, do not duplicate

- `TerminalContext`, `BrokerIdentity`, `InstrumentDescriptor`, and `TerminalSnapshot` remain the sole terminal/instrument metadata models.
- `TerminalObservationPort` remains the read-only metadata port; it is not expanded into a visual-capture or market-history catch-all.
- `MetaTrader5ObservationAdapter` remains the existing owner of the official MT5 API session lifecycle, process-global lock, initialization, and shutdown. A second adapter must not independently initialize/shutdown the same process-global API or introduce a competing lock.
- `OHLCBar` and `ConfirmedPivotDetector` remain the existing analysis model and detector. No parallel OHLC or Pivot model is permitted.
- `metadata_mapper.py` remains the only owner of the current allowlisted terminal metadata mapping.

## 3. Architecture decisions required before runtime code

### 3.1 MT5 session ownership

Before adding history/tick calls, refactor or extend the existing adapter through one shared, tested session owner. All MT5 API calls must serialize through the same process-global lock and one lifecycle boundary. Initialization/shutdown ownership must not be duplicated. Failure during initialization, query, and shutdown must preserve the primary error and report cleanup failure without masking it.

### 3.2 Bar timestamp semantics

The existing `OHLCBar.timestamp` denotes a completed bar's **close time**. MT5 `copy_rates_*` records identify bars by **open time**. These meanings must not be conflated.

Before mapping MT5 rates into the existing analysis model, define and test a transport/application observation that preserves the source open timestamp and explicit UTC basis. A close timestamp may be derived only when the exact timeframe/session semantics make it unambiguous. Calendar-month bars, broker sessions, DST, market closures, gaps, and provisional current bars must not be handled by adding a guessed fixed duration. Until a valid close instant and completed status are established, the observation must not be passed to the completed-bar pivot detector.

### 3.3 Numeric and quality semantics

- Convert source numeric values to `Decimal` through a documented, deterministic conversion; binary float must not become authoritative domain precision.
- Keep tick volume, real volume, spread, bid, ask, and last as distinct source-defined values.
- Preserve missing, unknown, stale, malformed, incomplete, out-of-order, discontinuous, and inconsistent states; never silently fill gaps or synthesize bars.
- Record requested and actually returned history range, truncation/terminal limits, source time, retrieval time, symbol, timeframe, and provenance.

### 3.4 Visual capture ownership

The visual adapter must be a separate Windows infrastructure adapter and a dedicated application port. It must not be added to `TerminalObservationPort` and must not own MT5 trading/API sessions. It may use the already-declared desktop dependencies (`pywinauto`, `mss`, OpenCV) only after confirming exact installed/runtime compatibility and supported Windows behavior.

Window identity must be validated using process ID, executable path, and expected main-window class/visibility state; title text alone is insufficient. Capture must reject minimized, zero-sized, occluded, unstable, or invalid image results rather than returning apparently valid chart evidence.

## 4. Implementation sequence and gates

1. **Baseline and overlap gate:** refresh branch/head, inspect all relevant destination files and tests, and confirm the proposed file paths do not already exist.
2. **Session contract gate:** define one shared MT5 session owner and tests for initialization, serialization, shutdown, and primary-error preservation.
3. **Market-data contract gate:** define request/response and quality semantics, including UTC/open-time/provisional-bar handling, before implementing retrieval.
4. **Visual contract gate:** define immutable capture metadata and a dedicated read-only capture port before implementing Windows capture.
5. **Unit and negative tests:** cover malformed responses, unknown identity, wrong process, multiple windows, minimized/occluded/unstable windows, invalid image bytes, stale/incomplete data, ordering, duplicates, gaps, and cleanup failures.
6. **Live acceptance:** run on the supported Windows/MT5 terminal and record commit SHA, terminal build, broker/server, symbol, timeframe, capture dimensions, commands, results, and limitations. Mocks do not count as live evidence.
7. **Read-back and review:** inspect the resulting diff and tests; open a draft PR. No direct changes to `main`, no force push, and no merge without review.

## 5. Acceptance criteria

### Eye — initial phase only

- Identifies exactly one eligible MT5 main window using process/executable/class evidence.
- Captures the chart workspace with stable geometry and valid image encoding.
- Reports symbol/timeframe only when independently and reliably available; otherwise reports unknown.
- Detects and rejects minimized, occluded, changing, or invalid captures.
- Has unit tests plus repeatable live Windows evidence.

OCR, candle recognition, chart structure, and analysis are explicitly out of scope until this phase passes.

### Ear — initial phase only

- Uses the existing MT5 API lifecycle owner.
- Preserves exact broker symbol, timeframe, UTC source timestamp, and retrieval/observation time.
- Distinguishes open-time from close-time and provisional from completed bars.
- Preserves volume/spread/tick/quote semantics and all quality limitations.
- Has negative/boundary tests and live evidence for the actual terminal/broker.

## 6. Stop conditions

Stop without adding runtime code if session ownership cannot be shared safely, bar completion/close-time cannot be established, source precision cannot be preserved, window identity is ambiguous, capture validity cannot be verified, or any proposed component overlaps an existing owner.

A documentation commit or successful mock test is not evidence that the eye or ear is operational.
