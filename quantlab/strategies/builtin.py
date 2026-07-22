"""
Built-in strategies.

These are deliberately simple and classic. They exist to exercise the engine
and to serve as honest baselines — the point of QuantLab is to test whether a
strategy actually beats buy-and-hold after costs, not to invent magic.
"""

from __future__ import annotations

from collections import deque

import pandas as pd

from quantlab.engine.portfolio import Order, Side
from quantlab.strategies.base import Strategy


class BuyAndHold(Strategy):
    """
    The baseline. Buy as much as possible on the first candle, then hold
    forever. Any active strategy must beat this to be worth the trouble.

    `cash_fraction` controls how much of available cash to deploy (1.0 = all).
    The engine tells us the buy price via the candle; we size the order from
    the cash the engine passes in.
    """

    def __init__(self, symbol: str, cash_fraction: float = 0.99) -> None:
        super().__init__(symbol)
        self.cash_fraction = cash_fraction
        self._bought = False

    def on_candle(self, candle: pd.Series, held_quantity: float) -> Order | None:
        if self._bought:
            return None
        self._bought = True
        # Quantity is sized by the engine from available cash; we signal intent
        # with a sentinel quantity of -1 meaning "use all allotted cash".
        return Order(symbol=self.symbol, side=Side.BUY, quantity=self._ALL_CASH)

    _ALL_CASH = 1e-9  # replaced by engine-side sizing; see note in engine

    def reset(self) -> None:
        self._bought = False


class SmaCrossover(Strategy):
    """
    Simple moving-average crossover — a classic trend follower.

    Go long when the short SMA crosses above the long SMA; exit when it crosses
    back below. Uses only closes seen so far (no look-ahead): each SMA is
    computed from a rolling window of past closes as they arrive.
    """

    def __init__(self, symbol: str, short_window: int = 10, long_window: int = 30) -> None:
        super().__init__(symbol)
        if short_window >= long_window:
            raise ValueError("short_window must be smaller than long_window")
        self.short_window = short_window
        self.long_window = long_window
        self._closes: deque[float] = deque(maxlen=long_window)
        self._prev_short_above: bool | None = None

    def _sma(self, window: int) -> float | None:
        """Average of the last `window` closes, or None if not enough data yet."""
        if len(self._closes) < window:
            return None
        recent = list(self._closes)[-window:]
        return sum(recent) / window

    def on_candle(self, candle: pd.Series, held_quantity: float) -> Order | None:
        self._closes.append(float(candle["close"]))

        short_sma = self._sma(self.short_window)
        long_sma = self._sma(self.long_window)

        # Not enough history yet to compute both averages.
        if short_sma is None or long_sma is None:
            return None

        short_above = short_sma > long_sma

        # On the very first fully-formed reading, just record state, don't trade.
        if self._prev_short_above is None:
            self._prev_short_above = short_above
            return None

        order: Order | None = None

        crossed_up = short_above and not self._prev_short_above
        crossed_down = not short_above and self._prev_short_above

        if crossed_up and held_quantity == 0:
            order = Order(symbol=self.symbol, side=Side.BUY, quantity=self._ALL_CASH)
        elif crossed_down and held_quantity > 0:
            order = Order(symbol=self.symbol, side=Side.SELL, quantity=held_quantity)

        self._prev_short_above = short_above
        return order

    _ALL_CASH = 1e-9

    def reset(self) -> None:
        self._closes.clear()
        self._prev_short_above = None