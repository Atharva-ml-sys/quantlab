"""
Strategy base class — the contract every strategy follows.

A strategy sees one candle at a time and returns an Order (or None). It never
touches the portfolio or applies costs itself; it only expresses intent. The
engine handles execution, look-ahead protection, and costs. This separation
keeps strategy code small and lets us write many strategies against one engine.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import pandas as pd

from quantlab.engine.portfolio import Order


class Strategy(ABC):
    """
    Base class for all strategies.

    Subclasses implement `on_candle`, which receives the current candle (a row
    of OHLCV data) plus the quantity currently held, and returns an Order to
    place, or None to do nothing.
    """

    # Validation metadata, read by the walk-forward and sensitivity code.
    # `sweep_params` names the two constructor parameters to vary (heatmap
    # rows, then columns); each grid gives the values tried for each of them,
    # in the same order. Other parameters stay fixed at the user's values.
    # Strategies with nothing to tune leave all three empty.
    sweep_params: tuple[str, ...] = ()
    sensitivity_grid: tuple[list[int], ...] = ()
    walkforward_grid: tuple[list[int], ...] = ()

    def __init__(self, symbol: str) -> None:
        self.symbol = symbol

    @abstractmethod
    def on_candle(self, candle: pd.Series, held_quantity: float) -> Order | None:
        """
        Decide what to do given the latest candle.

        Args:
            candle:        one row with date, open, high, low, close, ...
            held_quantity: units of `self.symbol` currently held (0 if flat)

        Returns:
            An Order to place, or None to hold.
        """

    def reset(self) -> None:
        """Clear any internal state so the strategy can be re-run cleanly."""