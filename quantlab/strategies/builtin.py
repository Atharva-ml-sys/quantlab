"""
Built-in strategies.

These are deliberately simple and classic. They exist to exercise the engine
and to serve as honest baselines — the point of QuantLab is to test whether a
strategy actually beats buy-and-hold after costs, not to invent magic.
"""

from __future__ import annotations

import math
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

    sweep_params = ("short_window", "long_window")
    sensitivity_grid = ([5, 10, 15, 20, 25, 30], [40, 50, 60, 70, 80])
    walkforward_grid = ([10, 15, 20, 25], [40, 50, 60])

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

class RsiReversion(Strategy):
    """
    RSI mean-reversion — buy weakness, sell strength.

    Go long when RSI crosses down through the oversold level; exit when it
    crosses up through the overbought level. RSI uses Wilder's smoothing (the
    standard definition charting tools show): the first average gain/loss is a
    simple mean over a `period`-change window, then each new change is blended
    in with weight 1/period. Only closes seen so far are used.
    """

    sweep_params = ("period", "oversold")
    sensitivity_grid = ([7, 10, 14, 21, 28], [20, 25, 30, 35, 40])
    walkforward_grid = ([10, 14, 21], [25, 30, 35])

    def __init__(
        self, symbol: str, period: int = 14, oversold: int = 30, overbought: int = 70
    ) -> None:
        super().__init__(symbol)
        if period < 2:
            raise ValueError("period must be at least 2")
        if not 0 < oversold < overbought < 100:
            raise ValueError("need 0 < oversold < overbought < 100")
        self.period = period
        self.oversold = oversold
        self.overbought = overbought
        self._changes: deque[float] = deque(maxlen=period)   # seed window only
        self._prev_close: float | None = None
        self._avg_gain: float | None = None
        self._avg_loss: float | None = None
        self._prev_rsi: float | None = None

    def _update_rsi(self, close: float) -> float | None:
        """Fold one close into the running averages; return RSI once seeded."""
        if self._prev_close is None:
            self._prev_close = close
            return None
        change = close - self._prev_close
        self._prev_close = close

        if self._avg_gain is None:
            self._changes.append(change)
            if len(self._changes) < self.period:
                return None
            self._avg_gain = sum(max(c, 0.0) for c in self._changes) / self.period
            self._avg_loss = sum(max(-c, 0.0) for c in self._changes) / self.period
        else:
            p = self.period
            self._avg_gain = (self._avg_gain * (p - 1) + max(change, 0.0)) / p
            self._avg_loss = (self._avg_loss * (p - 1) + max(-change, 0.0)) / p

        if self._avg_loss == 0:
            return 100.0 if self._avg_gain > 0 else 50.0
        rs = self._avg_gain / self._avg_loss
        return 100.0 - 100.0 / (1.0 + rs)

    def on_candle(self, candle: pd.Series, held_quantity: float) -> Order | None:
        rsi = self._update_rsi(float(candle["close"]))
        if rsi is None:
            return None

        # On the very first RSI reading, just record it, don't trade.
        if self._prev_rsi is None:
            self._prev_rsi = rsi
            return None

        order: Order | None = None

        crossed_below_oversold = rsi < self.oversold <= self._prev_rsi
        crossed_above_overbought = rsi > self.overbought >= self._prev_rsi

        if crossed_below_oversold and held_quantity == 0:
            order = Order(symbol=self.symbol, side=Side.BUY, quantity=self._ALL_CASH)
        elif crossed_above_overbought and held_quantity > 0:
            order = Order(symbol=self.symbol, side=Side.SELL, quantity=held_quantity)

        self._prev_rsi = rsi
        return order

    _ALL_CASH = 1e-9

    def reset(self) -> None:
        self._changes.clear()
        self._prev_close = None
        self._avg_gain = None
        self._avg_loss = None
        self._prev_rsi = None


class MacdCrossover(Strategy):
    """
    MACD crossover — a momentum trend follower.

    MACD = EMA(fast) − EMA(slow) of closes; the signal line is EMA(signal) of
    MACD. Go long when MACD crosses above its signal line; exit when it crosses
    back below. EMAs are recursive, so they're kept as running values (seeded
    with the first input, like pandas' ewm(adjust=False)) rather than a window.
    No trades until slow + signal candles have been seen, so the EMAs have
    settled before they're trusted.
    """

    sweep_params = ("fast", "slow")
    sensitivity_grid = ([6, 8, 10, 12, 15, 18], [20, 26, 32, 40, 50])
    walkforward_grid = ([8, 12, 15], [21, 26, 35])

    def __init__(self, symbol: str, fast: int = 12, slow: int = 26, signal: int = 9) -> None:
        super().__init__(symbol)
        if fast < 2:
            raise ValueError("fast must be at least 2")
        if fast >= slow:
            raise ValueError("fast must be smaller than slow")
        if signal < 2:
            raise ValueError("signal must be at least 2")
        self.fast = fast
        self.slow = slow
        self.signal = signal
        self._ema_fast: float | None = None
        self._ema_slow: float | None = None
        self._ema_signal: float | None = None
        self._n_seen = 0
        self._prev_macd_above: bool | None = None

    @staticmethod
    def _ema(prev: float | None, value: float, span: int) -> float:
        """One step of an exponential moving average with alpha = 2/(span+1)."""
        if prev is None:
            return value
        alpha = 2.0 / (span + 1)
        return prev + alpha * (value - prev)

    def on_candle(self, candle: pd.Series, held_quantity: float) -> Order | None:
        close = float(candle["close"])
        self._ema_fast = self._ema(self._ema_fast, close, self.fast)
        self._ema_slow = self._ema(self._ema_slow, close, self.slow)
        macd = self._ema_fast - self._ema_slow
        self._ema_signal = self._ema(self._ema_signal, macd, self.signal)
        self._n_seen += 1

        # Warm-up: let the EMAs settle before acting on them.
        if self._n_seen < self.slow + self.signal:
            return None

        macd_above = macd > self._ema_signal

        # On the very first settled reading, just record state, don't trade.
        if self._prev_macd_above is None:
            self._prev_macd_above = macd_above
            return None

        order: Order | None = None

        crossed_up = macd_above and not self._prev_macd_above
        crossed_down = not macd_above and self._prev_macd_above

        if crossed_up and held_quantity == 0:
            order = Order(symbol=self.symbol, side=Side.BUY, quantity=self._ALL_CASH)
        elif crossed_down and held_quantity > 0:
            order = Order(symbol=self.symbol, side=Side.SELL, quantity=held_quantity)

        self._prev_macd_above = macd_above
        return order

    _ALL_CASH = 1e-9

    def reset(self) -> None:
        self._ema_fast = None
        self._ema_slow = None
        self._ema_signal = None
        self._n_seen = 0
        self._prev_macd_above = None


class BollingerReversion(Strategy):
    """
    Bollinger Bands mean-reversion.

    Middle band = SMA of the last `period` closes; the outer bands sit
    `num_std` population standard deviations either side. Go long when the
    close crosses below the lower band (stretched to the downside); exit when
    it crosses back above the middle band (reverted to the mean). The bands are
    computed from a rolling window of closes seen so far, including the
    current one — the engine fills the order at the next open, so there is no
    look-ahead.
    """

    sweep_params = ("period", "num_std")
    sensitivity_grid = ([10, 15, 20, 25, 30, 40], [1, 2, 3])
    walkforward_grid = ([15, 20, 30], [1, 2, 3])

    def __init__(self, symbol: str, period: int = 20, num_std: int = 2) -> None:
        super().__init__(symbol)
        if period < 2:
            raise ValueError("period must be at least 2")
        if num_std <= 0:
            raise ValueError("num_std must be positive")
        self.period = period
        self.num_std = num_std
        self._closes: deque[float] = deque(maxlen=period)
        self._prev_below_lower: bool | None = None
        self._prev_above_middle: bool | None = None

    def _bands(self) -> tuple[float, float] | None:
        """(middle, lower) band from the window, or None if not enough data yet."""
        if len(self._closes) < self.period:
            return None
        middle = sum(self._closes) / self.period
        variance = sum((c - middle) ** 2 for c in self._closes) / self.period
        lower = middle - self.num_std * math.sqrt(variance)
        return middle, lower

    def on_candle(self, candle: pd.Series, held_quantity: float) -> Order | None:
        close = float(candle["close"])
        self._closes.append(close)

        bands = self._bands()
        if bands is None:
            return None
        middle, lower = bands

        below_lower = close < lower
        above_middle = close > middle

        # On the very first fully-formed reading, just record state, don't trade.
        if self._prev_below_lower is None:
            self._prev_below_lower = below_lower
            self._prev_above_middle = above_middle
            return None

        order: Order | None = None

        crossed_below_lower = below_lower and not self._prev_below_lower
        crossed_above_middle = above_middle and not self._prev_above_middle

        if crossed_below_lower and held_quantity == 0:
            order = Order(symbol=self.symbol, side=Side.BUY, quantity=self._ALL_CASH)
        elif crossed_above_middle and held_quantity > 0:
            order = Order(symbol=self.symbol, side=Side.SELL, quantity=held_quantity)

        self._prev_below_lower = below_lower
        self._prev_above_middle = above_middle
        return order

    _ALL_CASH = 1e-9

    def reset(self) -> None:
        self._closes.clear()
        self._prev_below_lower = None
        self._prev_above_middle = None
