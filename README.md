# MT5-HUMAN-INTELLIGENCE

> **Project status:** Architecture baseline / implementation not yet certified.  
> **Primary language:** Python.  
> **Target environment:** Windows desktop running the native MetaTrader 5 terminal.  
> **Interaction model:** Visual observation + mouse/keyboard for explicitly permitted, non-trading actions only.

## 1. Project purpose and non-negotiable boundaries

MT5-HUMAN-INTELLIGENCE is an independent visual desktop intelligence system. It observes the actual MetaTrader 5 application, interprets visible terminal and chart information, and performs only approved non-trading GUI operations. It must behave like a careful human operator: observe, identify the current state, plan one bounded action, validate permission, act, capture the resulting screen, and verify the outcome.

The chart is the **native MT5 chart**. Screenshots are the system's visual input and verification evidence; they are not a replacement chart and must not be used to fabricate a separate charting surface as if it were MT5.

### Absolute prohibitions

- No MetaTrader 5 Python package/API for terminal control, market data, account access, chart access, or trading.
- No MQL5 Expert Advisor, script, DLL bridge, socket bridge, or other in-terminal control bridge.
- No order placement, modification, cancellation, or closure.
- No position modification or closure.
- No Stop Loss / Take Profit modification.
- No interaction with Buy, Sell, Close, Modify, New Order, One-Click Trading, or equivalent execution controls.
- No automated trading, even if a future module or third-party dependency offers it.
- No invented broker, account, quote, symbol, candle, price, timeframe, chart-object, or terminal-state values.
- No fixed screen coordinates treated as universally valid. Coordinates must be recalculated from current visual evidence and display/window geometry.
- No claim of MT5 compatibility based solely on a mock, screenshot fixture, README, demo, or successful test against another application.

The safety boundary is enforced in code, not merely documented. All GUI input must pass through the single interaction gateway and its permission guard. Any ambiguous target, unexpected dialog, stale screenshot, changed window geometry, or failed verification must stop the action.

## 2. Seven-section engineering decomposition

Implementation is sequential. Each section has one accountable ownership boundary, explicit inputs/outputs, and an acceptance gate. A section is not complete because its files exist: it is complete only after implementation, tests, integration evidence, documentation, and repository-state checks pass.

### Section 1 — Foundation, configuration, and shared contracts

**Owned paths:** `core/`, `contracts/`, `config/`, package entry points and project-level build/test configuration.

**Single responsibility:** define application lifecycle, configuration semantics, error/event/state primitives, and the stable data contracts used between sections. This section does not inspect MT5 screens, read broker data, analyze charts, or control the mouse.

**Responsibilities**
- Application startup/shutdown and lifecycle orchestration.
- Strict YAML/environment configuration loading, validation, defaults, and secret handling.
- Central event envelope and event dispatch semantics.
- Application-level state transitions and concurrency rules.
- Typed domain errors and safe error propagation.
- Versioned shared contracts, protocols, identifiers, timestamps, confidence values, evidence references, and action/result envelopes.
- Dependency direction rules and import-boundary checks.

**Required shared contracts (initial minimum)**
- `Observation`: what was observed, when, from which source, and with what confidence.
- `VisualEvidence`: screenshot reference, capture metadata, window/display identity, region, and integrity metadata.
- `RecognitionResult`: recognized value, source region, confidence, and ambiguity status.
- `TerminalSnapshot`, `BrokerSnapshot`, `MarketWatchSnapshot`, `ChartSnapshot`: immutable snapshots of visually observed state.
- `ActionRequest`: requested non-trading operation, target, preconditions, and expiry.
- `ActionDecision`: allow/deny, policy rule, and reason.
- `ActionResult`: attempted operation, outcome, and failure category.
- `VerificationResult`: expected state, observed state, evidence, and pass/fail/indeterminate.
- `AnalysisReport`: conclusions linked to input observations and evidence.

Contracts must be immutable where practical, typed, versioned when compatibility requires it, and independent of UI toolkit, OCR engine, database, or MT5 implementation. No section may create a private competing definition of one of these shared concepts.

**Acceptance gate**
- Fresh environment can install from the lock file and start the application shell.
- Configuration validation, lifecycle, event/state behavior, error behavior, and contract serialization are tested.
- Import/dependency rules are machine-checked.
- No placeholder implementation or untyped catch-all interface is accepted.
- Contract changes have compatibility tests and an explicit impact review.

### Section 2 — Windows desktop and MT5 terminal discovery

**Owned paths:** `desktop/`, `terminal/`.

**Single responsibility:** identify the desktop/display/window context and determine whether the target MT5 terminal is present and in a recognizable state. This section does not OCR broker identity, interpret market values, operate chart tools, or own recurring monitoring schedules.

**Responsibilities**
- Detect Windows desktop sessions and display topology.
- Identify candidate MT5 windows and distinguish them from unrelated windows.
- Read window bounds, DPI/scaling, resolution, foreground/focus state, and geometry changes.
- Capture terminal-level visual state: visible, minimized, blocked by dialog, loading, disconnected/connected indicator when visually unambiguous.
- Navigate only safe terminal areas when explicitly requested by an authorized higher-level workflow.
- Produce timestamped terminal snapshots with evidence references.

**Ownership distinctions**
- `desktop_state.py` describes raw desktop/display/window facts.
- `terminal_state.py` describes the observed state of the MT5 application.
- Application-wide workflow state belongs only to `core/state_manager.py`.
- Recurring health checks and alert scheduling belong only to Section 7 monitoring/integration orchestration; this section exposes observations and probes, not a second monitoring framework.

**Acceptance gate**
- Tested on a real Windows session and a real MT5 terminal, including minimized, foreground/background, resized, different scaling, disconnected, and unexpected-dialog cases.
- Every reported state is traceable to fresh visual/window evidence.
- False-positive terminal identification and stale-window references are tested.
- No MT5 API, EA, bridge, or broker-specific hidden interface is used.

### Section 3 — Visual perception and broker/account identification

**Owned paths:** `vision/`, `broker/`.

**Single responsibility:** transform captured pixels into evidence-backed visual recognition results. It does not own screen capture, window discovery, mouse/keyboard execution, market analysis, or account operations.

**Responsibilities**
- Screenshot capture is owned by Section 2 through `desktop/screen_capture.py`; this section receives captured pixels and owns image preprocessing and visual interpretation.
- OCR, text-region detection, UI element detection, image matching, confidence scoring, and ambiguity handling.
- General screen-to-image coordinate mapping and evidence-region extraction.
- Visually read broker name, server, account identifier where permitted, account type, and account currency only when actually visible.
- Validate consistency between recognized identity fields and the visible terminal context.
- Apply privacy redaction before evidence is persisted or exposed to the interface.

**Ownership distinctions**
- `vision/coordinate_mapper.py` handles image/display coordinate transforms generally.
- Broker readers own semantic interpretation of broker/account text; OCR itself remains in `vision/text_recognition.py`.
- `visual_verifier.py` evaluates whether a visual target/result matches an expected visual condition; action-policy approval remains in Section 5.
- Credentials and secrets must never be extracted or persisted by the recognition layer.

**Acceptance gate**
- A labelled, versioned, privacy-reviewed corpus of real MT5 screenshots covers supported themes, scaling, layouts, languages, and failure states.
- Recognition reports precision/recall and false-positive/false-negative rates per field; confidence thresholds and abstention behavior are documented.
- Every recognized field links to its screenshot and source region.
- Unreadable or ambiguous values return unknown/indeterminate, never a guess.
- Tests include redaction and prevention of sensitive screenshot leakage.

### Section 4 — Market Watch, native chart reading, and native chart tools

**Owned paths:** `market_watch/`, `charts/`, `chart_tools/`.

**Single responsibility:** interpret visible Market Watch/chart state and perform permitted non-trading operations on the **native MT5 chart** through the Section 5 interaction gateway. It does not implement low-level mouse drivers, general OCR, broker identification, or market reasoning.

**Market Watch responsibilities**
- Read visible symbol rows and visible quote fields.
- Read bid/ask when both are legible; compute spread only from a validated pair with known units/precision.
- Select a symbol through a high-level request delegated to the interaction gateway; never synthesize or invent a symbol.
- Record missing, clipped, stale, or ambiguous quote values as unavailable.

**Chart responsibilities**
- Detect active chart, symbol, timeframe, visible price/time axes, chart geometry, zoom/scroll state, and visible chart objects.
- Change chart symbol/timeframe/zoom/scroll only through approved non-trading UI actions.
- Calibrate chart-relative coordinates from current screenshot and visible axes; recalibrate after geometry, scale, zoom, timeframe, or window changes.
- Read chart templates and objects only to the extent visibly available.
- Verify chart state after every requested change.

**Native chart-tool responsibilities**
- Detect and catalogue tools exposed by the current MT5 UI.
- Select and use native Trendline, channel, Fibonacci, Gann, Elliott, shape, text, and other supported drawing tools via visible UI controls.
- Select, edit, move, or delete chart objects only after identifying the intended object and verifying the target.
- Add/remove indicators only as explicitly approved non-trading chart operations.
- Verify the created/edited object visually, including anchors/geometry where observable.

**Ownership distinctions**
- `charts/chart_coordinates.py` converts between chart-local coordinates and visual chart semantics using calibration evidence.
- `vision/coordinate_mapper.py` performs only generic screen/image/display transforms.
- `charts/chart_objects_reader.py` reads and identifies existing visible objects.
- `chart_tools/object_selector.py`, `object_editor.py`, and `object_deleter.py` perform requested object operations through Section 5; they do not implement a second input driver.
- `chart_tools/drawing_verifier.py` verifies drawing outcomes; generic visual matching remains in Section 3.
- Market structure interpretation (trend, swings, support/resistance) belongs only to Section 6, not chart readers.

**Acceptance gate**
- Demonstrated on the native MT5 chart, not a separately rendered chart.
- Real-terminal tests cover symbol/timeframe changes, zoom/scroll, chart resizing, multiple charts, different DPI/scaling, object creation/edit/deletion, and verification failures.
- Each drawing operation has before/after screenshots, selected tool evidence, calibrated coordinates, and a verification result.
- If the chart cannot be calibrated confidently, the operation is refused.
- No MT5 API, MQL5 object API, EA, bridge, or hidden chart interface is used.

### Section 5 — Controlled visual interaction and safety enforcement

**Owned paths:** `interaction/`, `manual_trading/`, `security/`.

**Single responsibility:** provide the only permitted path for physical GUI input and enforce the project's non-trading safety policy. It does not decide what a market pattern means, recognize screen text, or independently implement chart/business workflows.

**Responsibilities**
- The only mouse/keyboard adapters in the entire application.
- One action gateway: validate request → check freshness/preconditions → authorize → execute bounded input → capture resulting state → verify → audit.
- Explicit allow-list of non-trading actions and deny-by-default behavior.
- Protected regions and protected controls, including all order-entry and position-execution surfaces.
- Emergency stop that prevents new input immediately and invalidates queued actions.
- Input rate/time bounds, focus checks, target-window checks, stale-evidence checks, and recovery on partial failure.
- Audit log of requested, denied, executed, interrupted, and verified actions.
- Manual-trading policy that formally defines prohibited operations and tests the prohibition.

**Single-source-of-truth safety design**
- `manual_trading/trading_policy.py` is the canonical domain policy defining prohibited trading capabilities and prohibited UI intents.
- `interaction/permissions/allowed_actions.py` translates the policy into the runtime allow-list; it must not redefine the policy.
- `blocked_regions.py` defines protected visual regions/control identities; `interaction_guard.py` enforces them.
- `execution_prohibition.py` is a policy enforcement adapter/testable facade only; it must not contain a second, divergent list of forbidden actions.
- `action_executor.py` is the sole low-level input executor. No other module may import PyAutoGUI/keyboard/mouse/Win32 input APIs directly.
- `action_verifier.py` checks outcome; it cannot grant permission or override a denial.

**Acceptance gate — hard blocker**
- Static architecture tests prove there is exactly one low-level input gateway.
- Static scans and dependency tests prove no trading API, MT5 Python package, MQL5 bridge, order-send call, or alternate input path exists.
- Safety tests prove prohibited actions are denied before any input is emitted.
- Protected regions are tested across window positions, scaling, resolution, and layout changes.
- Emergency stop is tested during queued and active workflows.
- Real-terminal supervised tests demonstrate only safe actions. A single unsafe click, bypass, or unverified action fails the entire section.
- Safety-critical code has complete branch coverage and no unresolved test or security finding.

### Section 6 — Market intelligence and evidence-based reasoning

**Owned paths:** `intelligence/`.

**Single responsibility:** reason over validated observations and chart representations supplied by earlier sections. It does not capture screens, control the terminal, read broker credentials, or execute GUI actions.

**Responsibilities**
- Build an environment context from versioned snapshots.
- Analyze trend, swing structure, support/resistance, price action, candles, patterns, volatility, and multiple timeframes.
- Track source freshness, timeframe consistency, missing observations, and conflicting evidence.
- Separate measured/recognized facts from derived interpretations and hypotheses.
- Calculate calibrated confidence; identify uncertainty and insufficient evidence.
- Produce reports with explicit evidence links, timestamps, assumptions, limitations, and reproducible calculations.

**Ownership distinctions**
- Section 4 owns chart pixels, axes, visible chart state, and chart-object manipulation.
- Section 6 owns semantic interpretation of validated chart observations.
- Section 6 cannot call desktop, mouse, keyboard, terminal navigation, or chart drawing controllers.
- Reasoning outputs are informational. They never become trading instructions or trigger execution controls.

**Acceptance gate**
- Unit tests use labelled, versioned fixtures and known expected outcomes.
- Integration tests consume real, evidence-backed observations from Sections 2–4.
- No analysis result may cite missing, stale, or fabricated source data.
- Confidence is evaluated against a labelled dataset; unsupported certainty is a failure.
- Reproducibility, conflicting inputs, insufficient data, and timeframe mismatch are tested.

### Section 7 — Storage, interface, monitoring, integration, and delivery

**Owned paths:** `storage/`, `interface/`, `monitoring/`, `scripts/`, `data/`, `tests/`, `docs/`, `.github/workflows/`.

**Single responsibility:** persist approved evidence/results, present system state, coordinate lifecycle/health reporting, and prove the integrated product. It does not duplicate recognition, chart, reasoning, or input logic.

**Responsibilities**
- Repositories for sessions, observations, screenshots, and analysis reports.
- Data retention, access control, encryption where appropriate, redaction, and deletion policy.
- Dashboard and panels that display evidence-backed terminal, broker, chart, analysis, and activity state.
- Cross-component monitoring and health aggregation.
- Diagnostic scripts that call public application interfaces; scripts must not create alternate MT5 control paths.
- Unit, integration, visual, safety, and end-to-end test orchestration.
- CI, quality gates, dependency/license checks, security scans, architecture checks, and release evidence.
- Documentation kept synchronized with actual implementation and test evidence.

**Acceptance gate**
- End-to-end workflow runs against a real MT5 terminal under supervision, without any trading operation.
- Evidence and audit trails are complete, privacy-filtered, and retrievable.
- Failure/restart/recovery and data-retention behavior are tested.
- CI is green; no unresolved high/critical security issue, failing test, lint/type error, architecture violation, or undocumented dependency remains.
- A release candidate is reproducible from the committed lock file.

## 3. Canonical project tree

This is the approved target tree. It is an architecture target, not a claim that these files already exist or are implemented. Create files only when their contract and implementation are ready. Do not create empty placeholders merely to make the tree look complete.

```text
MT5-HUMAN-INTELLIGENCE/
├── README.md
├── LICENSE
├── pyproject.toml
├── uv.lock
├── .python-version
├── .env.example
├── .gitignore
├── config/
│   ├── application.yaml
│   ├── display.yaml
│   ├── terminal.yaml
│   ├── broker.yaml
│   ├── recognition.yaml
│   ├── interaction.yaml
│   ├── chart.yaml
│   ├── analysis.yaml
│   └── security.yaml
├── src/
│   └── mt5_human/
│       ├── __init__.py
│       ├── main.py
│       ├── contracts/
│       │   ├── __init__.py
│       │   ├── observations.py
│       │   ├── evidence.py
│       │   ├── snapshots.py
│       │   ├── actions.py
│       │   ├── verification.py
│       │   └── analysis.py
│       ├── core/
│       │   ├── application.py
│       │   ├── lifecycle.py
│       │   ├── configuration.py
│       │   ├── event_bus.py
│       │   ├── state_manager.py
│       │   └── error_handler.py
│       ├── desktop/
│       │   ├── desktop_detector.py
│       │   ├── window_manager.py
│       │   ├── window_focus.py
│       │   ├── display_manager.py
│       │   ├── resolution_detector.py
│       │   ├── desktop_state.py
│       │   └── screen_capture.py
│       ├── vision/
│       │   ├── image_preprocessor.py
│       │   ├── image_analyzer.py
│       │   ├── object_detector.py
│       │   ├── text_recognition.py
│       │   ├── coordinate_mapper.py
│       │   └── visual_verifier.py
│       ├── terminal/
│       │   ├── terminal_detector.py
│       │   ├── terminal_recognition.py
│       │   ├── terminal_state.py
│       │   ├── terminal_navigation.py
│       │   └── connection_indicator.py
│       ├── broker/
│       │   ├── broker_detector.py
│       │   ├── broker_name_reader.py
│       │   ├── server_reader.py
│       │   ├── account_reader.py
│       │   ├── account_type_reader.py
│       │   ├── account_currency_reader.py
│       │   └── identity_validator.py
│       ├── market_watch/
│       │   ├── market_watch_reader.py
│       │   ├── symbol_reader.py
│       │   ├── quote_reader.py
│       │   ├── spread_reader.py
│       │   └── symbol_selector.py
│       ├── charts/
│       │   ├── chart_detector.py
│       │   ├── chart_reader.py
│       │   ├── chart_state.py
│       │   ├── chart_navigation.py
│       │   ├── chart_switcher.py
│       │   ├── timeframe_controller.py
│       │   ├── zoom_controller.py
│       │   ├── scroll_controller.py
│       │   ├── chart_coordinates.py
│       │   ├── chart_objects_reader.py
│       │   ├── chart_template_reader.py
│       │   └── chart_verification.py
│       ├── chart_tools/
│       │   ├── tool_detector.py
│       │   ├── tool_catalog.py
│       │   ├── drawing_controller.py
│       │   ├── trendline_tools.py
│       │   ├── channel_tools.py
│       │   ├── fibonacci_tools.py
│       │   ├── gann_tools.py
│       │   ├── elliott_tools.py
│       │   ├── shapes_tools.py
│       │   ├── text_tools.py
│       │   ├── indicator_tools.py
│       │   ├── object_selector.py
│       │   ├── object_editor.py
│       │   ├── object_deleter.py
│       │   └── drawing_verifier.py
│       ├── interaction/
│       │   ├── mouse/
│       │   │   ├── mouse_controller.py
│       │   │   ├── click_controller.py
│       │   │   ├── drag_controller.py
│       │   │   └── position_tracker.py
│       │   ├── keyboard/
│       │   │   ├── keyboard_controller.py
│       │   │   ├── shortcut_handler.py
│       │   │   └── input_controller.py
│       │   ├── actions/
│       │   │   ├── action_planner.py
│       │   │   ├── action_validator.py
│       │   │   ├── action_executor.py
│       │   │   └── action_verifier.py
│       │   └── permissions/
│       │       ├── allowed_actions.py
│       │       ├── blocked_regions.py
│       │       └── interaction_guard.py
│       ├── intelligence/
│       │   ├── environment/
│       │   │   ├── environment_context.py
│       │   │   ├── terminal_context.py
│       │   │   ├── broker_context.py
│       │   │   └── chart_context.py
│       │   ├── market_structure/
│       │   │   ├── trend_analysis.py
│       │   │   ├── swing_analysis.py
│       │   │   ├── support_resistance.py
│       │   │   ├── market_structure.py
│       │   │   └── price_action.py
│       │   ├── chart_analysis/
│       │   │   ├── candle_analysis.py
│       │   │   ├── pattern_detection.py
│       │   │   ├── volatility_analysis.py
│       │   │   └── multi_timeframe.py
│       │   └── reasoning/
│       │       ├── context_engine.py
│       │       ├── reasoning_engine.py
│       │       ├── confidence_engine.py
│       │       └── analysis_report.py
│       ├── manual_trading/
│       │   ├── trading_policy.py
│       │   ├── order_screen_detector.py
│       │   ├── position_screen_reader.py
│       │   ├── history_screen_reader.py
│       │   └── execution_prohibition.py
│       ├── monitoring/
│       │   ├── application_monitor.py
│       │   ├── terminal_monitor.py
│       │   ├── broker_monitor.py
│       │   ├── screen_monitor.py
│       │   └── interaction_monitor.py
│       ├── storage/
│       │   ├── database.py
│       │   ├── session_repository.py
│       │   ├── observation_repository.py
│       │   ├── screenshot_repository.py
│       │   └── analysis_repository.py
│       ├── interface/
│       │   ├── dashboard.py
│       │   ├── terminal_panel.py
│       │   ├── broker_panel.py
│       │   ├── chart_panel.py
│       │   ├── analysis_panel.py
│       │   └── activity_panel.py
│       └── security/
│           ├── credential_protection.py
│           ├── privacy_filter.py
│           ├── audit_logger.py
│           └── emergency_stop.py
├── tests/
│   ├── unit/
│   │   ├── contracts/
│   │   ├── core/
│   │   ├── desktop/
│   │   ├── vision/
│   │   ├── broker/
│   │   ├── market_watch/
│   │   ├── charts/
│   │   ├── chart_tools/
│   │   ├── interaction/
│   │   ├── intelligence/
│   │   ├── manual_trading/
│   │   ├── monitoring/
│   │   ├── storage/
│   │   └── security/
│   ├── integration/
│   │   ├── desktop/
│   │   ├── terminal/
│   │   ├── broker/
│   │   ├── market_watch/
│   │   ├── charts/
│   │   └── chart_tools/
│   ├── visual/
│   │   ├── screenshots/
│   │   ├── recognition/
│   │   └── verification/
│   ├── safety/
│   │   ├── test_no_order_execution.py
│   │   ├── test_blocked_regions.py
│   │   └── test_emergency_stop.py
│   └── end_to_end/
├── scripts/
│   ├── detect_mt5.py
│   ├── capture_screen.py
│   ├── inspect_terminal.py
│   ├── identify_broker.py
│   └── inspect_chart.py
├── data/
│   ├── screenshots/
│   ├── observations/
│   ├── reports/
│   └── database/
├── docs/
│   ├── PROJECT_SPECIFICATION.md
│   ├── ARCHITECTURE.md
│   ├── VISUAL_INTERACTION.md
│   ├── BROKER_IDENTIFICATION.md
│   ├── TERMINAL_RECOGNITION.md
│   ├── CHART_RECOGNITION.md
│   ├── HUMAN_INTERACTION.md
│   ├── MANUAL_TRADING_POLICY.md
│   ├── SECURITY.md
│   └── TEST_STRATEGY.md
└── .github/
    └── workflows/
        ├── ci.yml
        └── quality.yml
```

## 4. Dependency and ownership rules

The dependency direction is deliberately one-way:

```text
Section 1: contracts + core
       ↑
Section 2: desktop + terminal
       ↑
Section 3: vision + broker
       ↑
Section 4: market_watch + charts + chart_tools
       ↑
Section 5: interaction + manual_trading + security
       ↑
Section 6: intelligence
       ↑
Section 7: storage + interface + monitoring + integration
```

This is a delivery sequence, not permission for lower layers to import higher layers. The enforceable import direction is:

- `contracts` imports no project domain module.
- `core` may depend on contracts and configuration primitives only.
- Sections 2–6 may depend on contracts and the lower-level interfaces explicitly declared for them; they must not import peer implementation internals.
- Section 5 exposes a narrow interaction port. Section 4 and other callers submit typed requests; they never call OS input libraries directly.
- Section 6 consumes snapshots/observations and emits reports; it cannot call Section 5.
- Section 7 composes public interfaces. It must not reimplement their business logic.
- No circular imports. No reaching into another section's private helpers. Cross-section communication uses contracts and declared protocols only.

### Explicit overlap resolutions

| Potential overlap | Canonical owner | Boundary |
|---|---|---|
| Application state vs desktop state vs terminal state | Core / Desktop / Terminal respectively | App workflow state, raw OS facts, and MT5 facts are separate models. |
| Screenshot capture vs image interpretation | Desktop capture interface / Vision | Capture obtains pixels; Vision interprets them. |
| OCR vs broker/account reading | Vision / Broker | Vision extracts text; Broker assigns field meaning and validates identity. |
| Generic coordinates vs chart coordinates | Vision / Charts | Screen transforms vs calibrated chart-local price/time mapping. |
| Chart reading vs chart analysis | Charts / Intelligence | Pixels and visible chart facts vs market interpretation. |
| Existing drawing detection vs drawing mutation | Charts / Chart Tools | Read/identify vs create/edit/delete. |
| High-level action intent vs physical input | Feature module / Interaction | Feature submits request; Interaction is the only input executor. |
| Safety policy vs enforcement | Manual Trading policy / Interaction guard | One canonical prohibition policy; guard enforces it. |
| Monitoring vs component status | Monitoring / owning component | Components expose observations; Monitoring aggregates and schedules checks. |
| Data persistence vs data interpretation | Storage / domain owner | Storage persists typed records; domain modules own meaning. |
| UI presentation vs business logic | Interface / domain owner | UI renders and dispatches; domain modules decide and validate. |

If a new requirement appears to fit two modules, do not implement it twice. Update the ownership table and contract first, then assign one canonical owner.

## 5. Marginal dependency management

Dependencies are approved individually, not added because they are popular or convenient.

For every proposed package or service, record:
1. Exact capability required and the owning section.
2. Why the Python standard library or an existing approved dependency is insufficient.
3. Whether it introduces native binaries, OS permissions, background services, network access, telemetry, external data, or licensing obligations.
4. Supported Python/Windows versions and reproducible installation method.
5. Security, privacy, supply-chain, and maintenance risks.
6. Test seam and replacement strategy.
7. Lock-file and license evidence.

Rules:
- No dependency may bypass the visual-only or manual-only boundary.
- No network market-data provider, trading API, MT5 Python API, EA, or bridge.
- No direct OS input library outside the Section 5 adapter.
- OCR, computer vision, GUI automation, database, and UI frameworks must be selected through a documented decision record and tested in the target Windows environment.
- Pin and lock all runtime and development dependencies; use hashes where supported.
- Avoid duplicate libraries that solve the same responsibility.
- Optional dependencies must remain optional and fail closed when unavailable.
- A dependency is not accepted until its license, transitive dependencies, vulnerabilities, and actual runtime behavior are reviewed.

## 6. Section lock / release gate — no debt moves forward

A section is **OPEN** while being implemented. It becomes **CANDIDATE** only after its author reports complete evidence. It becomes **LOCKED** only after an independent acceptance review passes every gate below. A locked section is immutable for downstream work except through a reviewed change request.

### Mandatory lock checklist

- [ ] Scope and ownership are complete; no duplicated responsibility or undocumented interface.
- [ ] All assigned production files contain real implementations; no empty modules, stubs, fake behavior, or unapproved TODOs.
- [ ] Unit tests pass; integration tests for the section's declared boundaries pass.
- [ ] Visual/real-terminal tests pass wherever the section claims real MT5 behavior.
- [ ] Safety tests pass; no forbidden trading path or input bypass exists.
- [ ] Line and branch coverage meet the project threshold: at least 95% for production logic, and 100% branch coverage for safety-critical policy/guard code. Exclusions require explicit, reviewed justification.
- [ ] Static typing, lint, formatting, architecture/import checks, and security scans pass with no unexplained suppression.
- [ ] No known failing, flaky, skipped-without-justification, or quarantined test.
- [ ] No unresolved high/critical security issue, dependency/license issue, defect, or accepted-but-undocumented technical debt.
- [ ] Documentation, actual tree, configuration, and test evidence agree.
- [ ] Reproducible install/build/test succeeds from a clean checkout using the committed lock file.
- [ ] Evidence is archived: commit SHA, exact commands, tool versions, test output, coverage report, scan results, and real-terminal evidence where required.
- [ ] Review confirms no unrelated changes and no scope leakage.

### Branch and repository synchronization gate

No next section starts while the accepted work is stranded in a divergent branch or has unmerged changes.

1. Work from the agreed integration baseline; do not create extra branches for parallel speculative work.
2. Submit the completed section for review and merge only after its acceptance gate passes.
3. After merge, update the local checkout from the remote integration branch.
4. Verify the local integration branch and remote integration branch point to the same commit: **ahead = 0, behind = 0**.
5. Verify clean working tree, no untracked build/test artifacts, no unresolved conflicts, and no pending cherry-picks/rebases.
6. Verify CI against the merged commit, not only against a developer's local branch.
7. Record the lock manifest and only then authorize the next section.

If any check fails, the project remains at the current section. Do not hide debt by opening another branch, lowering thresholds, deleting tests, or moving unfinished work forward.

### Required lock record

Each section must publish a short evidence record containing: section ID, scope, commit SHA, dependency changes, public contracts, files changed, tests run, test counts, line/branch coverage, static/security results, real MT5 test evidence, known limitations (must be zero accepted debt), reviewer decision, and lock date. A lock is revoked if a later change breaks its contract or evidence.

## 7. Test evidence levels

Use explicit labels in reports:

- **L0 — Static:** source, dependency, license, import-boundary, and policy inspection.
- **L1 — Unit:** deterministic tests of individual functions/classes with controlled fixtures.
- **L2 — Component integration:** real components connected through their public contracts.
- **L3 — Visual fixture:** versioned MT5 screenshots with labelled expected recognition/verification results. This proves image handling only, not live GUI operation.
- **L4 — Live MT5 supervised:** actual Windows desktop and actual MT5 terminal; action, before/after evidence, and verification captured. Required for claims about terminal interaction or native chart tools.
- **L5 — End-to-end supervised:** complete approved workflow across sections, with audit trail and explicit confirmation that no trading operation occurred.

Never describe L0–L3 evidence as proof of live MT5 GUI compatibility. Every capability matrix must distinguish implemented, unit-tested, fixture-tested, live-terminal-tested, and locked.

## 8. Historical repository reference — future migration only

The following repository is recorded at the user's request as a **historical/reference source for a possible future upgrade**:

- https://github.com/Mohammad8917/MetaTrader-5

It is **not** the current project repository, not a dependency, not an implementation baseline, and not authorized for automatic copying or importing. MT5-HUMAN-INTELLIGENCE remains an independent project. Any future reuse or migration requires a separate source audit, exact commit pinning, license and dependency review, architecture mapping, security review, and explicit compatibility/safety tests against this project's visual-only and manual-only rules. No code from that repository may bypass the restrictions in this README.

## 9. Current implementation status

The tree and seven-section plan above define the target architecture only. They do not assert that the modules exist, that any percentage of the product is implemented, or that live MT5 behavior has been proven. Record progress only against committed code and reproducible test evidence.

**Initial state:** architecture defined; implementation and section locks pending.
