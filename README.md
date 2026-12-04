MT5-INTELLIGENCE/
├── README.md
├── pyproject.toml
├── .gitignore
├── .env.example
├── .github/
│   └── workflows/
│       └── ci.yml
├── config/
│   ├── default.yaml
│   ├── symbols.yaml
│   ├── timeframes.yaml
│   └── logging.yaml
├── docs/
│   ├── PROJECT_SPECIFICATION.md
│   ├── PHASE_0_DECISION_REGISTER.md
│   ├── PHASE0_REPORT.md
│   ├── ROADMAP.md
│   ├── INSTALL_AND_RECOVERY.md
│   └── CHANGELOG.md
├── scripts/
│   ├── probe_mt5.py
│   ├── probe_symbols.py
│   ├── probe_history.py
│   ├── probe_timezone.py
│   ├── run_live.py
│   └── run_backtest.py
├── core/
│   ├── __init__.py
│   ├── contracts.py
│   ├── errors.py
│   ├── status.py
│   └── events.py
├── mt5/
│   ├── __init__.py
│   ├── connection/
│   │   ├── __init__.py
│   │   ├── client.py
│   │   └── reconnect.py
│   ├── symbol_metadata/
│   │   ├── __init__.py
│   │   ├── models.py
│   │   └── discovery.py
│   └── market_data/
│       ├── __init__.py
│       ├── timeframes.py
│       ├── timeutil.py
│       ├── candles.py
│       ├── ticks.py
│       ├── validator.py
│       └── adaptive_lookback.py
├── mql5/
│   ├── Experts/
│   │   └── MT5IntelligenceBridge.mq5
│   └── Include/
│       ├── Bridge.mqh
│       └── ChartObjects.mqh
├── analysis/
│   ├── __init__.py
│   ├── common/
│   │   ├── __init__.py
│   │   ├── atr.py
│   │   └── indicators.py
│   ├── swings/
│   │   ├── __init__.py
│   │   └── pivots.py
│   ├── structure/
│   │   ├── __init__.py
│   │   ├── trend.py
│   │   └── bos_choch.py
│   ├── levels/
│   │   ├── __init__.py
│   │   ├── clustering.py
│   │   ├── touches.py
│   │   ├── zones.py
│   │   ├── breakouts.py
│   │   └── reference_levels.py
│   ├── trendlines/
│   │   ├── __init__.py
│   │   ├── trendline.py
│   │   └── channel.py
│   ├── liquidity/
│   │   ├── __init__.py
│   │   ├── equal_levels.py
│   │   └── sweeps.py
│   ├── order_blocks/
│   │   ├── __init__.py
│   │   └── detector.py
│   ├── fair_value_gaps/
│   │   ├── __init__.py
│   │   └── detector.py
│   ├── momentum/
│   │   ├── __init__.py
│   │   └── candle_strength.py
│   ├── multi_timeframe/
│   │   ├── __init__.py
│   │   └── alignment.py
│   ├── regime/
│   │   ├── __init__.py
│   │   ├── detector.py
│   │   └── tool_selector.py
│   └── evidence/
│       ├── __init__.py
│       ├── registry.py
│       ├── graph.py
│       └── provenance.py
├── signals/
│   ├── __init__.py
│   ├── entry_paths.py
│   ├── scoring.py
│   ├── late_entry.py
│   ├── validation.py
│   ├── engine.py
│   ├── lifecycle.py
│   └── decision_trace.py
├── chart/
│   ├── __init__.py
│   ├── adapter.py
│   ├── object_ids.py
│   └── layers.py
├── telegram/
│   ├── __init__.py
│   ├── notifier.py
│   ├── formatter.py
│   ├── outbox.py
│   └── reconciliation.py
├── storage/
│   ├── __init__.py
│   ├── db.py
│   ├── schema.sql
│   ├── repository.py
│   ├── checkpoints.py
│   ├── integrity.py
│   └── migrations/
│       └── 001_initial.sql
├── monitoring/
│   ├── __init__.py
│   ├── health.py
│   ├── heartbeat.py
│   └── logging_setup.py
├── backtesting/
│   ├── __init__.py
│   ├── data_source.py
│   ├── replay.py
│   ├── costs.py
│   ├── walk_forward.py
│   ├── metrics.py
│   ├── baseline_random.py
│   └── report.py
└── tests/
    ├── conftest.py
    ├── fixtures/
    │   ├── candles_valid.json
    │   ├── candles_gap.json
    │   ├── candles_duplicate.json
    │   ├── candles_future.json
    │   └── candles_stale.json
    ├── scenarios/
    │   ├── test_false_breakout.py
    │   ├── test_late_entry_after_spike.py
    │   ├── test_w1_h4_conflict.py
    │   ├── test_no_trend_market.py
    │   ├── test_mt5_disconnect_mid_analysis.py
    │   ├── test_telegram_disconnect_mid_send.py
    │   ├── test_restart_after_crash.py
    │   └── test_broker_dst_change.py
    ├── test_no_orders.py
    ├── test_no_secrets.py
    ├── test_single_time_source.py
    ├── mt5/
    │   ├── test_connection.py
    │   ├── test_symbol_discovery.py
    │   ├── test_timeutil.py
    │   └── test_candles_validator.py
    ├── analysis/
    │   ├── test_pivots.py
    │   ├── test_structure.py
    │   ├── test_clustering_touches.py
    │   ├── test_zones_breakouts.py
    │   ├── test_reference_levels.py
    │   ├── test_trendlines.py
    │   ├── test_liquidity.py
    │   ├── test_order_blocks_fvg.py
    │   ├── test_multi_timeframe.py
    │   ├── test_regime_selector.py
    │   ├── test_evidence_graph.py
    │   └── test_no_lookahead.py
    ├── signals/
    │   ├── test_engine.py
    │   ├── test_validation.py
    │   ├── test_late_entry.py
    │   ├── test_lifecycle.py
    │   └── test_decision_trace.py
    ├── chart/
    │   └── test_object_ids.py
    ├── telegram/
    │   ├── test_formatter.py
    │   ├── test_outbox.py
    │   └── test_retry_unknown.py
    ├── storage/
    │   ├── test_repository.py
    │   ├── test_integrity.py
    │   └── test_recovery.py
    ├── backtesting/
    │   ├── test_costs.py
    │   ├── test_walk_forward.py
    │   └── test_metrics.py
    ├── integration/
    │   └── test_live_pipeline.py
    ├── regression/
    │   └── test_tool_matrix_regression.py
    └── property/
        ├── test_pivot_no_repaint.py
        └── test_no_lookahead_property.py

## Mandatory Architecture Rules

### 1. MT5-ONLY MARKET DATA

- The connected MetaTrader 5 terminal is the **only permitted source of market data**.
- Live prices, ticks, candles, symbol metadata, and historical rates MUST be obtained through the MT5 terminal and its MQL5/Python interfaces.
- External market-data APIs, websites, vendors, feeds, or independent data providers MUST NOT be used.
- Every analysis, signal, chart, and backtesting component MUST receive market data through the internal MT5 market-data layer.
- No downstream module may independently fetch market data or establish its own external market-data connection.
- Local storage and caches are permitted only for data originally obtained from MT5; preserve source and timestamp provenance.
- If MT5 data is unavailable, stale, or invalid, the system MUST report the condition and stop or mark the affected analysis unavailable. It MUST NOT silently fall back to an external source or fabricate data.
- Non-market-data services (for example, Telegram notifications) do not become market-data sources and MUST NOT supply prices or candles.

**Required market-data flow:**

Broker server → MetaTrader 5 terminal → MT5 market-data adapter → validated internal data contracts → analysis/backtesting/signals → chart output.

### 2. PYTHON VERSION COMPATIBILITY

- The minimum supported Python version is **Python 3.13.17**.
- Python **3.13.17 and all later compatible Python 3.x releases** are the target runtime range.
- Code and dependencies MUST remain compatible with Python 3.13.17.
- Do not use syntax, standard-library behavior, or dependency versions that require a newer Python version than the declared minimum.
- The supported Python range MUST be declared consistently in project metadata, installation documentation, and CI configuration.
- Any dependency that does not support the minimum Python version MUST be rejected or replaced.

### 3. SINGLE RESPONSIBILITY PER FILE

- Every source file MUST have one clearly defined primary responsibility.
- A file MUST NOT combine unrelated domains, layers, or workflows.
- Each module MUST expose a cohesive, narrowly scoped interface.
- Shared contracts and common utilities belong in their designated modules; do not duplicate implementations across files.
- Cross-module work MUST be delegated through explicit interfaces rather than importing or modifying another module's internal implementation.
- Tests MUST verify the responsibility and public behavior of their corresponding module.
- If a file accumulates a second independent responsibility, split it into appropriately named modules and update its imports and tests.
- File names, module documentation, and tests MUST make the single responsibility clear.

These rules are mandatory for all future implementation, reviews, tests, and refactoring.

## Mandatory 20-File Phase Gate

Development MUST proceed in sequential batches of **no more than 20 implementation files**. The final approved project tree is the source of truth for file selection and placement.

### Required gate before starting the next batch

- Complete the current batch of up to 20 files before starting any file in the next batch.
- Complete and run the tests for every file and all affected integrations in the current batch.
- The current batch MUST NOT be accepted unless **100% of the required tests pass**. No unresolved failures, skipped required tests, or unexplained expected failures are permitted.
- Provide verifiable evidence for the result: test commands, environment and Python version, complete test output, coverage report, static/type/lint checks where configured, and a traceable mapping from requirements and files to their tests.
- Review architecture compliance, MT5-only market-data provenance, Python 3.13.17 minimum compatibility, single responsibility per file, dependency boundaries, and regressions against previously accepted batches.
- Critical behavior and failure paths MUST have explicit tests. Any uncovered requirement, unverified behavior, or missing evidence means the batch is NOT approved.
- Record the batch result and evidence in the project documentation before proceeding.

**Hard stop:** The next 20-file batch is strictly prohibited until the current batch has passed all required checks and its evidence has been reviewed and explicitly accepted. If any check fails or evidence is incomplete, stop, fix the current batch, and repeat the verification.

The quality target is a rigorous, independently verifiable, world-class engineering standard. A passing test suite is evidence against the defined requirements; it MUST NOT be represented as mathematical proof that the software is defect-free.

