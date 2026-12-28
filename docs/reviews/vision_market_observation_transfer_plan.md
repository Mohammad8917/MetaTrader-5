# Controlled Vision and Market Observation Transfer

**Status:** IN_PROGRESS — shared session lifecycle and source-preserving historical-bar observation are implemented and CI-verified; tick/quote and visual capabilities remain unimplemented; live MT5 acceptance is pending.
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
- `MetaTrader5SessionOwner` is the single lifecycle owner for the process-global MT5 API lock, initialization, and shutdown. `MetaTrader5ObservationAdapter` and `MetaTrader5MarketDataObservationAdapter` use an explicitly injected owner; no adapter may introduce a competing lock or independent lifecycle.
- `OHLCBar` and `ConfirmedPivotDetector` remain the existing analysis model and detector. No parallel OHLC or Pivot model is permitted.
- `metadata_mapper.py` remains the only owner of the current allowlisted terminal metadata mapping.

## 3. Architecture decisions required before runtime code

### 3.1 MT5 session ownership

Implemented: `MetaTrader5SessionOwner` serializes initialization, all API calls in the session, and shutdown. The metadata adapter uses it; the historical-bar adapter requires it by injection. Tests cover serialization, initialization failure, query failure, shutdown failure, and primary-error preservation. Future tick/quote adapters must use the same owner.

### 3.2 Bar timestamp semantics

The existing `OHLCBar.timestamp` denotes a completed bar's **close time**. MT5 `copy_rates_*` records identify bars by **open time**. These meanings must not be conflated.

Implemented for historical bars: `MarketDataRequest`, `SourceBarObservation`, and `MarketDataBatch` preserve UTC source open times and retrieval time. The adapter identifies the current bar through MT5 position zero; older rows are marked closed only when that marker is valid, the current row is provisional, and all rows remain unknown when the marker is unavailable/malformed. No close time is derived, and these observations are not passed to the completed-bar pivot detector.

### 3.3 Numeric and quality semantics

- Historical-bar prices are converted with `Decimal(str(value))`, preserving the float's shortest decimal representation without claiming extra precision or rounding to inferred digits.
- Tick volume, real volume, and spread are preserved as separate fields; bid/ask/last and tick events are not implemented yet.
- Malformed, incomplete, out-of-order, and inconsistent bars are rejected; duplicate/regressing/out-of-range rows are not silently reordered or synthesized.
- Requested range, actual first/last returned open times, returned count, source time, retrieval time, exact symbol, and timeframe are preserved.
- History coverage is explicitly `UNKNOWN`; a successful call is not treated as proof of completeness or freedom from terminal Max Bars limitations.

### 3.4 Visual capture ownership

The visual adapter must be a separate Windows infrastructure adapter and a dedicated application port. It must not be added to `TerminalObservationPort` and must not own MT5 trading/API sessions. It may use the already-declared desktop dependencies (`pywinauto`, `mss`, OpenCV) only after confirming exact installed/runtime compatibility and supported Windows behavior.

Window identity must be validated using process ID, executable path, and expected main-window class/visibility state; title text alone is insufficient. Capture must reject minimized, zero-sized, occluded, unstable, or invalid image results rather than returning apparently valid chart evidence.

## 4. Implementation sequence and gates

1. **Baseline and overlap gate:** complete for the current branch; re-check before every subsequent runtime change.
2. **Session contract gate:** implemented and unit/CI verified.
3. **Historical-bar contract gate:** implemented and unit/CI verified; history completeness remains unknown and live acquisition is not accepted.
4. **Visual contract gate:** not implemented; define immutable capture metadata and a dedicated read-only Windows capture port before runtime capture.
5. **Unit and negative tests:** session and historical-bar tests are implemented; visual, tick/quote, and live tests remain pending.
6. **Live acceptance:** pending on the supported Windows/MT5 terminal; record commit SHA, terminal build, broker/server, symbol, timeframe, capture dimensions, commands, results, and limitations. Mocks do not count as live evidence.
7. **Read-back and review:** inspect the resulting diff and tests; keep the PR draft. No direct changes to `main`, no force push, and no merge without review.

## 5. Acceptance criteria

### Eye — initial phase only

- Identifies exactly one eligible MT5 main window using process/executable/class evidence.
- Captures the chart workspace with stable geometry and valid image encoding.
- Reports symbol/timeframe only when independently and reliably available; otherwise reports unknown.
- Detects and rejects minimized, occluded, changing, or invalid captures.
- Has unit tests plus repeatable live Windows evidence.

OCR, candle recognition, chart structure, and analysis are explicitly out of scope until this phase passes.

### Ear — initial historical-bar phase

- The historical-bar port and adapter use the shared MT5 session owner.
- Exact requested symbol/timeframe, UTC source open time, retrieval time, OHLC, tick volume, real volume, and spread are preserved.
- Current-bar evidence controls CLOSED/PROVISIONAL/UNKNOWN classification; no close time is guessed.
- History coverage remains UNKNOWN until source/terminal limit evidence is implemented.
- Unit/negative tests and CI are green; live evidence for the actual terminal/broker remains pending.
- Tick/quote acquisition and feed-health monitoring are not yet implemented.

## 6. Stop conditions

Stop without adding runtime code if session ownership cannot be shared safely, bar completion/close-time cannot be established, source precision cannot be preserved, window identity is ambiguous, capture validity cannot be verified, or any proposed component overlaps an existing owner.

A documentation commit or successful mock test is not evidence that the eye or ear is operational.
