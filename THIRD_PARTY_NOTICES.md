# Third-party notices

## Adapted analytical algorithm

`src/metatrader/domain/analysis/pivots.py` adapts the causal fractal-pivot detection semantics from the MIT-licensed ta4j project. It is an adaptation, not a verbatim port.

- Upstream project: https://github.com/ta4j/ta4j
- Reviewed upstream commit: `f56c651c2c369ca920c844e51321bd7990009ac9`
- Relevant upstream sources:
  - https://github.com/ta4j/ta4j/blob/f56c651c2c369ca920c844e51321bd7990009ac9/ta4j-core/src/main/java/org/ta4j/core/indicators/FractalDetectionHelper.java
  - https://github.com/ta4j/ta4j/blob/f56c651c2c369ca920c844e51321bd7990009ac9/ta4j-core/src/main/java/org/ta4j/core/indicators/RecentFractalSwingHighIndicator.java
  - https://github.com/ta4j/ta4j/blob/f56c651c2c369ca920c844e51321bd7990009ac9/ta4j-core/src/test/java/org/ta4j/core/indicators/FractalDetectionHelperTest.java
- The applicable MIT license text and attribution are preserved in `licenses/MIT-ta4j.txt`.

The Python implementation adds immutable validated OHLC bars, Decimal prices, timezone-aware timestamps, asymmetric confirmation windows, bounded streaming state, deterministic plateau handling, and explicit pivot/confirmation indices. No ta4j strategy, trading, concurrency, cache, or broader framework code is copied.


## Adapted generic development infrastructure

The generic Python development-infrastructure configuration in this repository is adapted from the MIT-licensed [py-launch-blueprint](https://github.com/smorinlabs/py-launch-blueprint), reviewed at upstream commit `d3ada9f8cb609bdc748075c649f935b1240634ba`.

- Upstream author/copyright holder: Steve Morin.
- Upstream license: MIT; the license text is preserved at `licenses/MIT-py-launch-blueprint.txt`.
- Internal tested reference implementation: [MetaTrader-53](https://github.com/Mohammad8917/MetaTrader-53), commit `7b0b51a48e8ff3679e17dffe80da89b80e9808d4`; its Windows CI and CodeQL runs succeeded on that exact commit.
- Adapted scope: Python packaging/tool configuration, lock-based dependency management, Windows CI quality/security/build checks, CodeQL workflow, dependency update automation, and repository hygiene configuration.
- No product source code, trading logic, analytical algorithms, MT5 adapter implementation, product architecture, or tests from the upstream template are copied. Project identity, package configuration, and architectural contracts are adapted to this repository.

The upstream project and its license are recorded for provenance; the successful CI results of the internal reference repository do not replace independent verification in this repository.


## Adapted read-only MetaTrader 5 Python adapter

The read-only terminal-observation adapter adapts the process-global session serialization, attach/detach lifecycle, and fake-API testing seam from the MIT-licensed Vibe-Trading project. It is not a verbatim port; the implementation is constrained to the destination's existing observation port and metadata mapper.

- Upstream project: https://github.com/HKUDS/Vibe-Trading
- Reviewed commit: \`30accc2bdba99a27b91d9571acbf50ae20ded154\`
- Relevant upstream files:
  - \`agent/src/trading/connectors/mt5/_client.py\`
  - \`agent/src/trading/connectors/mt5/reads.py\`
  - \`agent/tests/test_mt5_connector.py\`
- Upstream license: MIT; exact license text preserved at \`licenses/MIT-vibe-trading.txt\`.
- Adapted scope: read-only terminal metadata observation, process-global API serialization, bounded initialization, safe shutdown, lazy optional SDK import, and fake API tests.
- No order, position mutation, execution, risk-sizing, account credential, or portfolio code is copied.
- Source dossier: \`docs/reviews/sources/vibe-trading-mt5-connector.md\`.
