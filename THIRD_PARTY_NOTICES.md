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
