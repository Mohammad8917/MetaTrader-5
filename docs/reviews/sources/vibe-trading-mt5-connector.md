# Supplemental source dossier: Vibe-Trading MT5 connector

## Scope and decision

- Upstream: https://github.com/HKUDS/Vibe-Trading
- Reviewed ref: \`main\`
- Reviewed commit: \`30accc2bdba99a27b91d9571acbf50ae20ded154\`
- License: MIT; exact license text preserved in \`licenses/MIT-vibe-trading.txt\`.
- Decision: \`ADAPT\` only the read-only MetaTrader5 API session lifecycle, process-global serialization pattern, dependency-injection seam, and fail-closed error handling. This is a supplemental implementation source for the terminal-observation task; it does not replace or expand the fixed six core references in section 16.4.

## Source files inspected

| Upstream path | Blob SHA | Review result |
|---|---|---|
| \`agent/src/trading/connectors/mt5/_client.py\` | \`77684f50d8eea140fa41f70757e73b843efdd773\` | Process-global lock, initialize/shutdown lifecycle, lazy optional SDK import, typed errors and FakeMT5 seam |
| \`agent/src/trading/connectors/mt5/reads.py\` | \`6cc3fbf50e7b9518ae53ef80e09e9404682be16b\` | Read-only quote, symbol and history access; historical retrieval is not a completeness-aware downloader |
| \`agent/tests/test_mt5_connector.py\` | \`324c3c19ed74aea0225f9cf8dc01038ed09e06d4\` | 96 test functions in this module; FakeMT5-based lifecycle, identity, symbol, quote, history, order and serialization cases |

The upstream repository's CI run \`52338261532\` completed successfully on the reviewed commit. Its Python test shards ran on Python 3.11 and 3.14. These tests are primarily offline/fake-module tests; they do not prove an actual broker/terminal connection. The Windows jobs in that run validate separate desktop/background lifecycle paths, not this MT5 adapter against a live terminal.

## Exact scope adapted into the destination

- Serialize access to the official MetaTrader5 module because its API is process-global.
- Use bounded initialization timeout and guaranteed API-session shutdown.
- Lazy-load the optional Windows-only SDK and permit a fake API object for deterministic tests.
- Fail closed when initialization fails, terminal connectivity is not explicitly true, metadata responses are missing, or response shapes are invalid.
- Reuse the destination's existing \`TerminalObservationPort\`, \`map_terminal_snapshot\`, and domain metadata models.
- Preserve exact broker symbol names; do not infer suffixes or aliases.
- Read only terminal metadata, account company/server/currency, and the symbol catalogue. The destination adapter exposes no order or position mutation methods and does not request credentials.

Destination files:
- \`src/metatrader/adapters/metatrader/python_api.py\`
- \`tests/unit/test_metatrader_python_api.py\`
- \`tests/integration/test_live_mt5_observation.py\`

## Explicit exclusions

No upstream order submission, order cancellation, position closing, risk sizing, portfolio logic, login/password configuration, account-profile switching, suffix guessing, market-data streaming, or Rust/C++/MQL5 bridge code was copied.

The upstream \`get_historical_bars\` tests cover mapping/timeframe selection and a missing response; they do not establish history completeness, missing-range accounting, tick-stream continuity, feed freshness, or recovery. Therefore no upstream historical downloader or streaming implementation is accepted by this dossier.

## Compatibility and dependency decision

MetaQuotes' \`MetaTrader5\` package release \`5.0.6231\` publishes Windows x64 wheels for CPython 3.13 and 3.14, but not CPython 3.15. PyPI also reports no build provenance for those wheels. The package is therefore not added to the mandatory dependency set or \`uv.lock\`. The live probe is intended for a Windows x64 Python 3.13/3.14 environment with the official package installed manually. Unit tests remain runnable on the destination's Python 3.13–3.15 matrix using the injected fake API.

## Destination verification boundary

The adapter's local fake-API test suite was exercised before commit with 37 passing tests and 100% statement and branch coverage for \`python_api.py\`. This is isolated pre-commit evidence, not the destination CI result and not live MT5 acceptance. The committed destination CI must independently verify formatting, lint, strict typing, architecture boundaries, and all tests.

The live integration test is opt-in. It requires \`MT5_LIVE_TEST=1\`; \`MT5_TERMINAL_PATH\` may identify a specific terminal when multiple installations exist, and \`MT5_TEST_SYMBOL\` may assert an exact broker symbol. No password or account number is passed by this adapter.

## Final status

- Read-only adapter implementation: present; destination CI pending at dossier creation.
- Fake API behavior and branch coverage: locally verified before commit.
- Real terminal attachment: \`UNPROVEN\` until the user runs the opt-in Windows integration test.
- Historical bars, ticks/quotes, feed health, completeness, backpressure and recovery: remain outside this adapter's scope and are not marked complete.
