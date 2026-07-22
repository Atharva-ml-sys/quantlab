"""
The backtest engine — an event-driven simulator.

It walks candles in chronological order and, crucially, executes a strategy's
order on the NEXT candle's open, never the same candle that produced it. That
one rule makes look-ahead bias structurally impossible: a decision made from
today's close can only be acted on at tomorrow's open, exactly as in live
trading.

For each candle:
  1. Fill any order pending from the previous candle, at this candle's open.
  2. Show this candle to the strategy and capture its new order (pending).
  3. Record end-of-candle equity (marked at this candle's close).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

import pandas as pd

from quantlab.engine.costs import CostModel, ZeroCostModel
from quantlab.engine.portfolio import Order, Portfolio, Side
from quantlab.strategies.base import Strategy

logger = logging.getLogger(__name__)


@dataclass
class Trade:
    """A single executed fill, recorded for later analysis."""

    date: pd.Timestamp
    symbol: str
    side: str
    quantity: float
    price: float          # actual fill price after slippage
    cost: float           # transaction charges paid
    cash_after: float


@dataclass
class BacktestResult:
    """Everything a run produces: the equity curve and the trade log."""

    equity_curve: pd.DataFrame          # date, equity
    trades: list[Trade] = field(default_factory=list)
    initial_cash: float = 0.0
    final_equity: float = 0.0

    @property
    def total_return_pct(self) -> float:
        if self.initial_cash == 0:
            return 0.0
        return (self.final_equity - self.initial_cash) / self.initial_cash * 100

    @property
    def n_trades(self) -> int:
        return len(self.trades)


class Engine:
    """
    Runs one strategy over one symbol's candle history.

    The 'sentinel quantity' from strategies (a tiny placeholder meaning "use all
    available cash") is resolved here into a real share count, because only the
    engine knows how much cash is available and what the fill price will be.
    """

    # Strategies emit this tiny quantity to mean "size it from all my cash".
    ALL_CASH_SENTINEL = 1e-9

    def __init__(
        self,
        strategy: Strategy,
        cost_model: CostModel | None = None,
        initial_cash: float = 100_000.0,
    ) -> None:
        self.strategy = strategy
        self.cost_model = cost_model or ZeroCostModel()
        self.initial_cash = initial_cash

    def run(self, candles: pd.DataFrame) -> BacktestResult:
        """
        Execute the backtest over a DataFrame of candles (date, open, high,
        low, close, ... ordered ascending by date).
        """
        if candles.empty:
            raise ValueError("Cannot run a backtest on empty candle data")

        candles = candles.sort_values("date").reset_index(drop=True)
        symbol = self.strategy.symbol

        portfolio = Portfolio(cash=self.initial_cash)
        self.strategy.reset()

        trades: list[Trade] = []
        equity_dates: list[pd.Timestamp] = []
        equity_values: list[float] = []

        pending: Order | None = None

        for _, candle in candles.iterrows():
            date = candle["date"]
            open_price = float(candle["open"])
            close_price = float(candle["close"])

            # --- 1. Fill any order pending from the previous candle ---
            if pending is not None:
                self._execute(pending, symbol, date, open_price, portfolio, trades)
                pending = None

            # --- 2. Ask the strategy for a new decision on this candle ---
            held = portfolio.position(symbol).quantity
            order = self.strategy.on_candle(candle, held_quantity=held)
            if order is not None:
                pending = order  # will fill at NEXT candle's open

            # --- 3. Record equity, marked at this candle's close ---
            equity = portfolio.total_value({symbol: close_price})
            equity_dates.append(date)
            equity_values.append(equity)

        # Any order left pending after the last candle is simply not filled
        # (there is no next candle to fill it at — a deliberate, honest choice).

        equity_curve = pd.DataFrame(
            {"date": equity_dates, "equity": equity_values}
        )
        final_equity = equity_values[-1] if equity_values else self.initial_cash

        logger.info(
            "Backtest complete: %d candles, %d trades, final equity %.2f (%.2f%%)",
            len(candles), len(trades), final_equity,
            (final_equity - self.initial_cash) / self.initial_cash * 100,
        )

        return BacktestResult(
            equity_curve=equity_curve,
            trades=trades,
            initial_cash=self.initial_cash,
            final_equity=final_equity,
        )

    def _execute(
        self,
        order: Order,
        symbol: str,
        date: pd.Timestamp,
        open_price: float,
        portfolio: Portfolio,
        trades: list[Trade],
    ) -> None:
        """Fill one order at the given candle's open, applying costs."""
        fill_price = self.cost_model.fill_price(order.side, open_price)

        if order.side == Side.BUY:
            quantity = self._resolve_buy_quantity(order, fill_price, portfolio)
            if quantity <= 0:
                return  # not enough cash to buy even one unit
            cost = self.cost_model.charges(Side.BUY, fill_price, quantity)
            # Guard: trim quantity if costs would push us over available cash.
            while quantity > 0 and fill_price * quantity + cost > portfolio.cash:
                quantity -= 1
                cost = self.cost_model.charges(Side.BUY, fill_price, quantity)
            if quantity <= 0:
                return
            portfolio.buy(symbol, quantity, fill_price, cost=cost)

        else:  # SELL
            held = portfolio.position(symbol).quantity
            quantity = held if order.quantity == self.ALL_CASH_SENTINEL else order.quantity
            quantity = min(quantity, held)
            if quantity <= 0:
                return
            cost = self.cost_model.charges(Side.SELL, fill_price, quantity)
            portfolio.sell(symbol, quantity, fill_price, cost=cost)

        trades.append(
            Trade(
                date=date, symbol=symbol, side=order.side.value,
                quantity=quantity, price=fill_price, cost=cost,
                cash_after=portfolio.cash,
            )
        )

    def _resolve_buy_quantity(
        self, order: Order, fill_price: float, portfolio: Portfolio
    ) -> float:
        """
        Turn a buy order into a concrete share count. The sentinel means "spend
        all available cash"; otherwise use the explicit quantity.
        """
        if order.quantity == self.ALL_CASH_SENTINEL:
            # Rough sizing; the cost guard in _execute trims the final unit or two.
            return float(int(portfolio.cash / fill_price))
        return order.quantity