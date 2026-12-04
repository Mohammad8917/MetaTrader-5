from types import SimpleNamespace

import pytest

from core.contracts import SymbolMetadata
from core.errors import DataValidationError, MT5OperationError
from mt5.symbol_metadata import SymbolDiscovery
from mt5.symbol_metadata.models import SymbolMetadata as ExportedSymbolMetadata


class FakeClient:
    def __init__(self, values: dict[str, object]) -> None:
        self.values = values
        self.calls: list[tuple[str, tuple[object, ...]]] = []

    def call(self, operation: str, *args: object) -> object:
        self.calls.append((operation, args))
        value = self.values[operation]
        if isinstance(value, Exception):
            raise value
        return value


def test_symbol_metadata_public_export_is_canonical_type() -> None:
    assert ExportedSymbolMetadata is SymbolMetadata


def test_discover_maps_mt5_symbol_record() -> None:
    client = FakeClient({
        "symbol_info": SimpleNamespace(
            name="EURUSD", digits=5, point=0.00001, trade_tick_size=0.00001,
            trade_contract_size=100000, currency_base="EUR",
            currency_profit="USD", currency_margin="USD",
        )
    })
    result = SymbolDiscovery(client).discover(" EURUSD ")
    assert result.name == "EURUSD"
    assert result.digits == 5
    assert client.calls == [("symbol_info", ("EURUSD",))]


@pytest.mark.parametrize("name", ["", " ", None, 4])
def test_discover_rejects_invalid_symbol_name(name: object) -> None:
    with pytest.raises(ValueError):
        SymbolDiscovery(FakeClient({})).discover(name)  # type: ignore[arg-type]


def test_discover_rejects_invalid_mt5_metadata() -> None:
    client = FakeClient({"symbol_info": SimpleNamespace(name="EURUSD", digits=5)})
    with pytest.raises(DataValidationError):
        SymbolDiscovery(client).discover("EURUSD")
    client = FakeClient({"symbol_info": SimpleNamespace(name=None, digits=5, point=0.1)})
    with pytest.raises(DataValidationError):
        SymbolDiscovery(client).discover("EURUSD")
    client = FakeClient({"symbol_info": None})
    with pytest.raises(DataValidationError):
        SymbolDiscovery(client).discover("EURUSD")


def test_available_symbols_is_sorted_unique_and_ignores_invalid_names() -> None:
    client = FakeClient({
        "symbols_get": (
            SimpleNamespace(name="GBPUSD"),
            SimpleNamespace(name="EURUSD"),
            SimpleNamespace(name="GBPUSD"),
            SimpleNamespace(name=""),
            SimpleNamespace(name=3),
        )
    })
    assert SymbolDiscovery(client).available_symbols() == ("EURUSD", "GBPUSD")


def test_available_symbols_rejects_non_iterable_result() -> None:
    with pytest.raises(MT5OperationError, match="non-iterable"):
        SymbolDiscovery(FakeClient({"symbols_get": None})).available_symbols()
