from __future__ import annotations

import os

import pytest

from metatrader.adapters.metatrader.python_api import MetaTrader5ObservationAdapter

pytestmark = [pytest.mark.integration, pytest.mark.windows]


def test_live_mt5_terminal_observation() -> None:
    if os.environ.get("MT5_LIVE_TEST") != "1":
        pytest.skip("Set MT5_LIVE_TEST=1 to run against a locally running MT5 terminal")

    terminal_path = os.environ.get("MT5_TERMINAL_PATH") or None
    expected_symbol = os.environ.get("MT5_TEST_SYMBOL")
    snapshot = MetaTrader5ObservationAdapter(terminal_path=terminal_path).capture_snapshot()

    assert snapshot.context.connected is True
    assert snapshot.context.product
    assert snapshot.context.version
    assert snapshot.instruments
    if expected_symbol:
        assert any(item.symbol == expected_symbol for item in snapshot.instruments)
