"""Bounded lookback sizing policy.

Responsibility: calculate requested history depth; fetching history belongs to adapters.
Version: v1.00
Python: 3.13.17+
"""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AdaptiveLookback:
    minimum_bars: int = 100
    maximum_bars: int = 5000
    growth_factor: float = 1.5

    def __post_init__(self) -> None:
        if self.minimum_bars < 1 or self.maximum_bars < self.minimum_bars:
            raise ValueError("Invalid lookback bounds")
        if self.growth_factor <= 1:
            raise ValueError("growth_factor must be greater than 1")

    def next_size(self, current_bars: int, *, data_insufficient: bool) -> int:
        if current_bars < 0:
            raise ValueError("current_bars cannot be negative")
        if not data_insufficient:
            return max(self.minimum_bars, min(current_bars, self.maximum_bars))
        grown = max(self.minimum_bars, int(current_bars * self.growth_factor))
        return min(grown, self.maximum_bars)
