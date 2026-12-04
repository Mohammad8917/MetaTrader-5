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
