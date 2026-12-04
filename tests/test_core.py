from datetime import UTC, datetime, timedelta, timezone

import pytest

from core import __version__
from core.contracts import Candle, SymbolMetadata, Tick
from core.errors import (
    ApplicationError,
    ConfigurationError,
    DataValidationError,
    MT5OperationError,
    MT5UnavailableError,
)
from core.events import DomainEvent
from core.status import ComponentStatus


def test_package_version_and_exception_hierarchy() -> None:
    assert __version__ == "1.00"
    assert issubclass(MT5UnavailableError, ApplicationError)
    assert issubclass(MT5OperationError, ApplicationError)
    assert issubclass(DataValidationError, ValueError)
    assert issubclass(ConfigurationError, ValueError)


def test_component_status_values() -> None:
    assert {item.value for item in ComponentStatus} == {
        "initializing", "ready", "degraded", "unavailable", "stopped"
    }


def test_candle_normalizes_timestamp_and_is_immutable() -> None:
    zone = timezone(timedelta(hours=3))
    candle = Candle(datetime(2026, 1, 1, tzinfo=zone), 1, 3, 0.5, 2, 4, 1, 2)
    assert candle.timestamp.tzinfo == UTC
    assert candle.timestamp.hour == 21
    with pytest.raises((AttributeError, TypeError)):
        candle.close = 3  # type: ignore[misc]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"timestamp": datetime(2026, 1, 1), "open": 1, "high": 2, "low": 0, "close": 1},
        {"timestamp": "2026-01-01", "open": 1, "high": 2, "low": 0, "close": 1},
        {"timestamp": datetime.now(UTC), "open": float("nan"), "high": 2, "low": 0, "close": 1},
        {"timestamp": datetime.now(UTC), "open": 1, "high": 0, "low": 0, "close": 1},
        {"timestamp": datetime.now(UTC), "open": 1, "high": 3, "low": 2, "close": 1},
        {"timestamp": datetime.now(UTC), "open": 1, "high": 2, "low": 0, "close": 1, "tick_volume": -1},
        {"timestamp": datetime.now(UTC), "open": 1, "high": 2, "low": 0, "close": 1, "spread": 1.2},
        {"timestamp": datetime.now(UTC), "open": True, "high": 2, "low": 0, "close": 1},
    ],
)
def test_candle_rejects_invalid_values(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        Candle(**kwargs)  # type: ignore[arg-type]


def test_tick_validation_and_utc_normalization() -> None:
    tick = Tick(datetime(2026, 1, 1, tzinfo=UTC), 1.1, 1.2, 1.15, 2.5)
    assert tick.ask > tick.bid
    with pytest.raises(ValueError, match="Ask"):
        Tick(tick.timestamp, 1.2, 1.1)
    with pytest.raises(ValueError, match="finite"):
        Tick(tick.timestamp, 1, 2, volume=float("inf"))
    with pytest.raises(ValueError, match="volume"):
        Tick(tick.timestamp, 1, 2, volume=-1)
    with pytest.raises(ValueError, match="timezone-aware"):
        Tick(datetime(2026, 1, 1), 1, 2)


def test_symbol_metadata_validates_all_numeric_and_text_fields() -> None:
    metadata = SymbolMetadata("EURUSD", 5, 0.00001, 0.00001, 100000, "EUR", "USD", "USD")
    assert metadata.name == "EURUSD"
    assert metadata.point == 0.00001
    for kwargs in (
        {"name": " ", "digits": 5, "point": 0.1},
        {"name": None, "digits": 5, "point": 0.1},
        {"name": "EURUSD", "digits": -1, "point": 0.1},
        {"name": "EURUSD", "digits": True, "point": 0.1},
        {"name": "EURUSD", "digits": 5, "point": 0},
        {"name": "EURUSD", "digits": 5, "point": float("nan")},
        {"name": "EURUSD", "digits": 5, "point": 0.1, "trade_tick_size": -1},
        {"name": "EURUSD", "digits": 5, "point": 0.1, "currency_base": 3},
    ):
        with pytest.raises(ValueError):
            SymbolMetadata(**kwargs)  # type: ignore[arg-type]


def test_domain_event_normalizes_and_deep_freezes_builtin_payload_containers() -> None:
    source = {
        "symbol": "EURUSD",
        "nested": {"values": [1, 2]},
        "tags": {"market", "tick"},
        "count": 3,
    }
    event = DomainEvent(" tick ", source, datetime(2026, 1, 1, tzinfo=UTC), " id ")
    source["symbol"] = "GBPUSD"
    assert event.event_type == "tick"
    assert event.event_id == "id"
    assert event.payload["symbol"] == "EURUSD"
    assert event.payload["nested"]["values"] == (1, 2)
    assert event.payload["tags"] == frozenset({"market", "tick"})
    with pytest.raises(TypeError):
        event.payload["symbol"] = "XAUUSD"  # type: ignore[index]
    with pytest.raises(TypeError):
        event.payload["nested"]["other"] = 3  # type: ignore[index]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"event_type": ""},
        {"event_type": 4},
        {"event_type": "tick", "event_id": " "},
        {"event_type": "tick", "event_id": 7},
        {"event_type": "tick", "payload": []},
        {"event_type": "tick", "occurred_at": datetime(2026, 1, 1)},
        {"event_type": "tick", "occurred_at": "not a datetime"},
    ],
)
def test_domain_event_rejects_invalid_envelope(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        DomainEvent(**kwargs)  # type: ignore[arg-type]
