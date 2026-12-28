"""
Strategy factory — turns an API request into a concrete Strategy instance.

The frontend sends a strategy key and a dict of parameters; this maps them to
the actual strategy classes, validating that the parameters make sense. Keeping
this in one place means adding a new strategy to the API is a small change:
a branch in build_strategy and an entry in STRATEGY_CLASSES.
"""

from __future__ import annotations

from quantlab.strategies.base import Strategy
from quantlab.strategies.builtin import (
    BollingerReversion,
    BuyAndHold,
    MacdCrossover,
    RsiReversion,
    SmaCrossover,
)


class StrategyError(ValueError):
    """Raised when a strategy key or its parameters are invalid."""


# Key -> class, so callers (e.g. validation) can read a strategy's sweep metadata.
STRATEGY_CLASSES: dict[str, type[Strategy]] = {
    "buy_and_hold": BuyAndHold,
    "sma_crossover": SmaCrossover,
    "rsi_reversion": RsiReversion,
    "macd_crossover": MacdCrossover,
    "bollinger_reversion": BollingerReversion,
}


def strategy_class(key: str) -> type[Strategy]:
    """Look up the class for a strategy key."""
    try:
        return STRATEGY_CLASSES[key]
    except KeyError:
        raise StrategyError(f"Unknown strategy: {key}") from None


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

    if key == "rsi_reversion":
        period = int(params.get("period", 14))
        oversold = int(params.get("oversold", 30))
        overbought = int(params.get("overbought", 70))
        if period < 2:
            raise StrategyError("period must be at least 2")
        if not 0 < oversold < overbought < 100:
            raise StrategyError("need 0 < oversold < overbought < 100")
        return RsiReversion(symbol, period=period, oversold=oversold, overbought=overbought)

    if key == "macd_crossover":
        fast = int(params.get("fast", 12))
        slow = int(params.get("slow", 26))
        signal = int(params.get("signal", 9))
        if fast < 2 or signal < 2:
            raise StrategyError("fast and signal must be at least 2")
        if fast >= slow:
            raise StrategyError("fast must be smaller than slow")
        return MacdCrossover(symbol, fast=fast, slow=slow, signal=signal)

    if key == "bollinger_reversion":
        period = int(params.get("period", 20))
        num_std = int(params.get("num_std", 2))
        if period < 2:
            raise StrategyError("period must be at least 2")
        if num_std <= 0:
            raise StrategyError("num_std must be positive")
        return BollingerReversion(symbol, period=period, num_std=num_std)

    raise StrategyError(f"Unknown strategy: {key}")
