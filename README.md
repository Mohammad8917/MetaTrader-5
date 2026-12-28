# MetaTrader-5

Windows-first MetaTrader 5 desktop application foundation.

## Runtime and engineering baseline

- CPython 3.13 and newer; Windows CI explicitly tests 3.13, 3.14, and 3.15.
- Dependencies are locked with `uv.lock`; the base runtime dependency set is intentionally empty.
- Ruff, strict mypy, import-boundary checks, security scanning, distribution builds, and 100% statement/branch coverage are enforced by CI configuration.
- The canonical product scope and acceptance requirements are recorded in [the Product Capabilities Notebook](docs/PRODUCT_CAPABILITIES_NOTEBOOK.md).

## Implemented foundation

- Validated domain models for terminal context and instrument metadata.
- Pure, allowlisted mapping of terminal metadata into domain models.
- A read-only adapter boundary for the official MetaTrader 5 Python API.
- A shared, injectable `MetaTrader5SessionOwner` that serializes MT5 API initialization, calls, and shutdown.
- A separate read-only historical-bar observation port and adapter using the shared session owner.
- Source-preserving bar observations with UTC open times, retrieval timestamps, separate tick/real volume and spread, current-bar completion evidence, and explicit unknown history coverage.
- A causal confirmed-pivot detector using immutable Decimal OHLC values.

The historical-bar adapter does not invent close times, infer missing candles, or claim that a requested history range is complete. These implementations do not establish live-terminal acceptance by themselves.

## Not yet proven as product capabilities

The current source tree does not yet provide a complete Windows terminal/window discovery adapter, screenshot capture, chart-axis calibration, tick/quote acquisition, feed freshness/recovery, drawing execution and post-draw verification, or the complete multi-timeframe market-analysis engine. Historical-bar behavior still requires live acceptance against a real supported MT5 terminal and broker.

A configured dependency, protocol, directory, passing unit test, or green CI run must not be presented as proof of real MT5 behavior. Live acceptance requires a controlled Windows installation with a real connected terminal and recorded evidence.

## Development

Install the locked Windows development environment:

```powershell
uv sync --locked --extra desktop --group dev
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked mypy src/metatrader
uv run --locked lint-imports
uv run --locked pytest
```
