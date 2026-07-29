"""
Strategy factory — turns an API request into a concrete Strategy instance.

The frontend sends a strategy key and a dict of parameters; this maps them to
the actual strategy classes, validating that the parameters make sense. Keeping
this in one place means adding a new strategy to the API is a one-line change.
"""

from __future__ import annotations

from quantlab.strategies.base import Strategy
from quantlab.strategies.builtin import BuyAndHold, SmaCrossover


class StrategyError(ValueError):
    """Raised when a strategy key or its parameters are invalid."""


def build_strategy(symbol: str, key: str, params: dict[str, int]) -> Strategy:
    """Construct a strategy from an API key and parameter dict."""
    if key == "buy_and_hold":
        return BuyAndHold(symbol)

    if key == "sma_crossover":
        short = int(params.get("short_window", 20))
        long = int(params.get("long_window", 50))
        if short >= long:
            raise StrategyError("short_window must be smaller than long_window")
        return SmaCrossover(symbol, short_window=short, long_window=long)

    raise StrategyError(f"Unknown strategy: {key}")