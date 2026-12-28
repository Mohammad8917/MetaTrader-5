# Market-data requirements

## 1. Purpose and ownership

The market-data domain owns normalized time-series concepts, instrument identity, units, ordering, freshness, validity invariants, and data provenance.

The MetaTrader adapter owns communication with the locally connected terminal and translation of terminal responses into domain contracts. It must not move broker-specific transport details into domain models.

The persistence adapter owns storage mechanics, retention, indexing, and retrieval. Persistence must not silently change the meaning, precision, timestamp, ordering, or provenance of market observations.

This document defines requirements and acceptance boundaries. It does not authorize terminal operations, prescribe an implementation prematurely, or claim that a requirement is already implemented.

## 2. Data coverage domains

The system must define and assess coverage separately for the following data domains. Availability is broker-, symbol-, terminal-, and timeframe-dependent and must be observed rather than assumed.

### 2.1 Terminal, broker, and instrument metadata

Capture and preserve, where the terminal exposes them:

- Terminal product and build/version, connection state, and observation time.
- Exact broker company and server identity when available.
- Exact broker symbol name, description, symbol path, and any observed alias or display label as separate values.
- Base, quote, profit, and margin currencies when supplied; unknown values remain unknown and must not be inferred from a symbol name.
- Digits, point, tick size, tick value, contract size, volume minimum/maximum/step, and other contract constraints exposed by the terminal.
- Trading mode, availability/selection state, and trading sessions or schedule metadata where exposed.
- The source and observation time for each metadata snapshot; metadata must be refreshable and must not be represented as current after it becomes stale.

A canonical asset identity may support classification or comparison, but must never replace the exact broker instrument identity or imply equal prices, contract terms, tick rules, sessions, or tradability.

### 2.2 Historical bars and OHLC time series

For each bar series, preserve and validate:

- Exact broker symbol and timeframe identity.
- Open, high, low, and close values using exact decimal semantics; binary floating-point must not become the domain's authoritative price representation.
- Bar timestamp with an explicit time basis and documented meaning (including whether it denotes bar open or close).
- Volume fields as distinct source-defined quantities; do not silently conflate tick volume, real volume, or other broker-provided volume measures.
- Bar completion/provisional status when available.
- Source identity, retrieval/observation time, and the request range or snapshot boundary needed to reproduce the series.

Validate OHLC consistency, finite values, timestamp awareness, ordering, duplicate timestamps, gaps, missing bars, incomplete bars, and any source-specific constraints before data enters analysis.

A missing bar must remain missing. The system must not synthesize a candle, interpolate a price, or assume continuous trading time unless a separately specified and explicitly labeled transformation authorizes it.

### 2.3 Tick and quote observations

Where supported by the terminal and broker, the data boundary must be able to represent:

- Bid, ask, and last prices as distinct optional observations; absence must not be replaced with a guessed value.
- Tick timestamp and its source time basis.
- Available tick flags or event attributes without assigning unsupported semantics.
- Tick size/precision validation against the exact instrument metadata where the relevant rule is known.
- Duplicate, out-of-order, delayed, stale, and discontinuous observations.

The absence of a tick-data capability must be reported as unavailable or unverified for the affected terminal/symbol. Bar data must not be presented as tick-level evidence.

### 2.4 Volume and liquidity-related source data

Volume fields must retain their original meaning, unit, source, and aggregation period. Tick volume and real volume are not interchangeable.

If a derived profile or distribution allocates a bar's volume across price levels, it must be labeled as an estimate and must document its allocation method and limitations. It must not be described as actual traded volume at each price unless the source provides that level of evidence.

Spread, quote availability, and other liquidity-related observations must be distinguished from derived estimates. Missing or unsupported fields remain unknown.

## 3. Identity, isolation, and provenance

Every market-data observation and derived series must remain bound to its exact context:

- Broker/server identity where available.
- Exact terminal symbol identifier, not merely a display name or guessed alias.
- Timeframe and data kind (bar, tick, quote, or other explicitly defined observation).
- Source timestamp and observation/retrieval timestamp.
- Snapshot, request, or sequence boundary sufficient to explain which source observations were used.
- Transformation or normalization version when data has been transformed.

Symbol selection is an explicit context boundary. Data, history, caches, calculations, evidence, and derived results from one symbol or broker must never leak into another. Prefixes, suffixes, and aliases must not be resolved by guessing.

Watch, Analyze, and Active Chart are distinct operational concepts. Changing the active chart must not silently stop independent monitoring or analysis of other selected instruments. A failure affecting one symbol must not corrupt or unnecessarily stop other symbols.

## 4. Time, ordering, and session semantics

All timestamps crossing into the domain must have an explicit, validated time basis. Naive timestamps are not acceptable as authoritative event times.

The system must distinguish source event time from local observation time. It must document terminal/server time conversion, UTC normalization, daylight-saving transitions, and display-time conversion without changing the underlying event instant.

For bars and ticks:

- Ordering rules must be explicit and deterministic.
- Duplicate or regressing timestamps must be rejected, quarantined, or handled by a documented source-specific policy; they must never be silently reordered into apparently valid data.
- Bar timestamp semantics (open time versus close time) must be consistent across adapters and consumers.
- Elapsed time and bar-slot progression must remain distinct. Market closures and gaps mean adjacent bars do not necessarily represent equal elapsed-time intervals.
- Session boundaries, holidays, missing intervals, and broker-specific trading schedules must not be guessed from a generic market calendar.

## 5. Data quality and validity states

Boundary validation must distinguish at least:

- Missing: required source data or metadata was not supplied.
- Unknown: the source cannot establish a value or state.
- Stale: the observation exceeds a defined, context-specific freshness policy.
- Malformed: type, encoding, numeric, timestamp, or structural validation failed.
- Incomplete: a bar, response, history range, or snapshot is not complete.
- Out of order: source timestamps or sequence values violate the ordering contract.
- Discontinuous: an unexpected gap, duplicate, or sequence break exists.
- Inconsistent: fields conflict with each other or with validated instrument metadata.
- Valid: all applicable checks passed for the declared scope.

These states must not be collapsed into a single boolean or silently converted to defaults. A quality assessment must include the affected symbol/data kind/timeframe, observation time, detected condition, applicable policy, and whether the data is usable, restricted, or rejected.

Freshness thresholds must be explicit and context-specific. They must account for data kind, timeframe, market session, expected source cadence, and terminal state. A market closure must not be mislabeled as a feed failure, and an active market with a frozen feed must not be treated as healthy.

The system must fail safely when data required for an analysis is stale, incomplete, malformed, contradictory, or insufficient. It must expose the reason and abstain from unsupported analysis rather than fabricate continuity or certainty.

## 6. History coverage and retrieval boundaries

For each requested symbol and timeframe, the system must establish:

- Whether the symbol is available from the connected terminal.
- Whether the requested history range is available.
- The actual first and last observations returned.
- Whether the response is complete, truncated, limited by terminal settings, or otherwise constrained.
- Whether the latest bar is provisional or closed.
- Whether gaps or duplicate observations exist within the returned range.
- The number of observations and the exact range actually validated.

A successful retrieval call is not proof that the requested range is complete. The returned range and its limitations must be recorded. Insufficient history must be reported explicitly and must not be padded with invented observations.

Refresh, pagination/chunking, and retry behavior must preserve deterministic ordering and avoid duplicate or missing ranges. Repeated retrieval of the same immutable source range should be reconcilable and reproducible within the source's documented behavior.

## 7. Resource limits, concurrency, and recovery

Data acquisition and processing must have explicit limits for queues, buffers, caches, concurrent symbols, and history requests. Backpressure and overload behavior must be observable; unbounded memory growth is not acceptable.

Per-symbol failures, disconnections, market closures, and stale feeds must have isolated health and recovery states. Recovery must re-establish the data boundary and reconcile the latest known sequence/timestamp before declaring the feed healthy.

Retries must be bounded and must not silently duplicate observations or change their order. A restart must not turn old cached data into apparently fresh data. Cache entries must retain source identity, observation time, and validity metadata.

No numeric throughput or concurrency target is implied by this document. Such limits require measurement on the supported Windows/MT5 environment and must be recorded with the tested hardware, terminal, broker, symbol set, and workload.

## 8. Analysis and downstream-use constraints

Consumers must receive data together with its identity, time semantics, quality state, and provenance. A consumer must not infer missing metadata or bypass boundary validation.

Derived values must be distinguishable from source observations. Transformations must declare their inputs, parameters, version, output units, and limitations.

Analysis must not use future observations to revise a result that was already represented as available at an earlier point in time. Any event requiring later confirmation must carry both its source/pivot time and its confirmation time. Historical evaluation must preserve the information that would have been available at each decision point.

A data-quality failure must propagate to dependent analysis and drawing operations. An invalid or stale source must not produce apparently valid signals, anchors, or chart annotations.

## 9. Acceptance and verification requirements

Acceptance must be evidence-based and repeatable. At minimum, tests must cover:

- Valid and invalid OHLC values, non-finite prices, invalid numeric types, and decimal precision preservation.
- Naive timestamps, timezone-aware timestamps, daylight-saving transitions, timestamp regressions, duplicates, and out-of-order data.
- Missing, stale, malformed, incomplete, truncated, and contradictory source responses.
- Provisional versus completed bars and the declared timestamp meaning.
- Missing intervals, market gaps, session boundaries, and irregular elapsed-time spacing.
- Tick/quote field absence, delayed observations, duplicate ticks, and source-specific flags where supported.
- Distinction between tick volume and real volume, and explicit labeling of estimated volume distributions.
- Broker symbol prefixes/suffixes, exact symbol identity, ambiguous aliases, and unknown metadata.
- Multiple symbols and brokers, symbol switching, independent failures, and prevention of cross-symbol cache or analysis leakage.
- Terminal disconnection, reconnect, stale cache, retry, restart, and recovery reconciliation.
- History-range completeness, chunk boundaries, duplicate prevention, and reproducible replay.
- Bounded resource behavior, backpressure, and isolated degradation under load.
- Prefix invariance, future-data mutation, causal confirmation boundaries, and deterministic replay for time-dependent analysis.

Tests must include positive cases, negative cases, boundary cases, and negative controls where practical. Assertions must validate behavior and invariants, not merely object construction or line execution. Property-based and mutation testing should be used for high-risk data and temporal invariants where they add meaningful detection power.

Live acceptance must be performed against the actual supported MT5 terminal and broker environment. It must record repository commit SHA, code SHA, terminal/build, broker/server, symbol, timeframe, data range, environment, commands, results, and limitations. Unit tests or mocks do not prove live terminal behavior.

## 10. Existing destination boundaries and current evidence

This section records the implementation boundary observed during the document review; it is not a declaration that the complete market-data requirements have been met.

The destination contains:

- `TerminalContext`, `BrokerIdentity`, `InstrumentDescriptor`, and `TerminalSnapshot` in `src/metatrader/domain/market_data/terminal_context.py`.
- `map_terminal_snapshot` in `src/metatrader/adapters/metatrader/metadata_mapper.py`, which maps an allowlisted subset of local terminal/account/symbol metadata and avoids retaining credentials and unrelated account fields.
- `TerminalObservationPort` in `src/metatrader/application/ports/terminal_observation.py`, which remains read-only terminal metadata observation.
- `MetaTrader5SessionOwner` in `src/metatrader/adapters/metatrader/session.py`, which owns the process-global MT5 lock, initialization, and shutdown lifecycle.
- `MetaTrader5ObservationAdapter` in `src/metatrader/adapters/metatrader/python_api.py`, which implements the metadata port through the shared session owner and does not expose order or position mutation methods.
- `MarketTimeframe`, `MarketDataRequest`, `SourceBarObservation`, `MarketDataBatch`, `BarCompletion`, `CompletionEvidence`, and `HistoryCoverage` in `src/metatrader/domain/market_data/rates.py`. These preserve MT5 bar-open time separately from the completed-bar close-time semantics of the analysis model.
- `MarketDataObservationPort` in `src/metatrader/application/ports/market_data_observation.py` and `MetaTrader5MarketDataObservationAdapter` in `src/metatrader/adapters/metatrader/market_data.py`. The adapter uses `copy_rates_range` for history and `copy_rates_from_pos(..., 0, 1)` to identify the terminal's current bar. It requires an explicitly injected `MetaTrader5SessionOwner`.
- `OHLCBar`, `ConfirmedPivot`, and `ConfirmedPivotDetector` in `src/metatrader/domain/analysis/pivots.py`, including Decimal OHLC values, timezone-aware close timestamps, completed-bar checks, ordered input, and causal pivot confirmation.

The historical-bar adapter preserves UTC source open times and retrieval times, exact requested symbol/timeframe, OHLC values, tick volume, real volume, and spread as separate fields. It converts MT5 float prices through `Decimal(str(value))` without claiming precision beyond the source float or applying undocumented rounding. It classifies bars as closed/provisional only when the current-bar marker is valid; otherwise completion remains unknown. Duplicate, regressing, out-of-range, malformed, and OHLC-inconsistent rows are rejected rather than silently reordered or repaired.

`MarketDataBatch.history_coverage` deliberately remains `UNKNOWN`. The adapter records the requested range and actual returned first/last open times and count, but does not yet prove that the requested range is complete or that the terminal's Max Bars setting did not limit the result. A successful retrieval call is not a completeness guarantee. No close timestamp is inferred from a fixed timeframe duration, and no source bar is automatically converted into the existing analysis `OHLCBar`.

The following remain unproven by the code inspected for this review and require separate implementation and acceptance evidence before being marked complete:

- Live terminal attachment and metadata observation through `MetaTrader5ObservationAdapter`; offline fake-API tests do not prove a real terminal connection.
- Live historical-bar acquisition against the target terminal/broker, history completeness, and terminal Max Bars limit reporting.
- Tick/quote acquisition and source-specific Bid/Ask/Last/tick-flag semantics.
- Tick-level volume observations or volume-at-price; bar tick volume and real volume are preserved separately but do not establish volume distribution within a bar.
- Feed freshness, freeze detection, gap classification, and per-symbol health/recovery.
- History range limits, pagination/chunking, and deterministic reconciliation.
- Persistence, cache freshness, bounded buffering, and backpressure.
- Live multi-symbol isolation and broker-specific behavior.
- End-to-end data-quality propagation into analysis and drawing.

Do not create parallel terminal metadata models, duplicate the existing instrument mapper, or introduce a second OHLC/Pivot model to satisfy these gaps. Extend existing ownership boundaries only after the missing contract and its owner are established.

## 11. Change control

Any proposed data-domain component must identify the exact requirement it satisfies and demonstrate that no existing destination component already owns that responsibility. If ownership overlaps, do not copy or add the component; resolve the boundary first.

Changes must preserve exact source meaning and unknown states. No inferred broker values, fabricated market observations, silent defaults, hidden exclusions, or claims of live support without reproducible evidence are acceptable.
