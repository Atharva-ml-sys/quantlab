"""
Paper trading engine — runs a strategy forward on live prices with virtual money.

Where the backtest engine replays history, this steps a strategy forward one
observation at a time on the latest available price. It fetches the current
price, appends it to the stored history, asks the strategy for a signal, and
acts on it against a persistent virtual portfolio. No real money moves; this is
forward-testing — the honest sequel to a backtest, on data the strategy has
never seen.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import yfinance as yf

from quantlab.data.reader import load_candles
from quantlab.engine.costs import IndianEquityCostModel
from quantlab.engine.portfolio import Side


@dataclass
class PaperState:
    """A paper portfolio's current position."""

    symbol: str
    strategy: str
    params: dict
    cash: float
    quantity: float
    avg_price: float

    @property
    def is_holding(self) -> bool:
        return self.quantity > 0


@dataclass
class StepResult:
    """The outcome of advancing a paper portfolio by one price observation."""

    price: float
    signal: str                 # 'buy', 'sell', or 'hold'
    action_taken: str           # human-readable description
    cash: float
    quantity: float
    avg_price: float
    portfolio_value: float      # cash + holdings at the current price
    traded: bool


def _latest_price(symbol: str) -> float | None:
    """Fetch the most recent available closing price for a symbol."""
    try:
        data = yf.Ticker(symbol).history(period="5d", interval="1d")
        if data.empty:
            return None
        return float(data["Close"].iloc[-1])
    except Exception:
        return None


def _sma_signal(prices: pd.Series, short: int, long: int) -> str:
    """
    Return the current SMA-crossover signal from a price series.

    'buy' when the short SMA is above the long SMA (uptrend), 'sell' when it is
    below, 'hold' when there isn't enough data to decide.
    """
    if len(prices) < long:
        return "hold"
    short_sma = prices.rolling(short).mean().iloc[-1]
    long_sma = prices.rolling(long).mean().iloc[-1]
    if pd.isna(short_sma) or pd.isna(long_sma):
        return "hold"
    return "buy" if short_sma > long_sma else "sell"


def step_paper_portfolio(state: PaperState) -> StepResult:
    """
    Advance a paper portfolio by one live price observation.

    Fetches the latest price, computes the strategy signal from stored history
    plus that price, and buys, sells, or holds accordingly against the virtual
    portfolio. Costs are applied through the same Indian equity cost model the
    backtest uses, so paper results stay comparable to backtested ones.
    """
    price = _latest_price(state.symbol)
    if price is None:
        # No live price available — hold and report the current value on entry.
        value = state.cash + state.quantity * state.avg_price
        return StepResult(
            price=0.0, signal="hold", action_taken="No live price available",
            cash=state.cash, quantity=state.quantity, avg_price=state.avg_price,
            portfolio_value=value, traded=False,
        )

    # Build the price series: stored history + the fresh live price.
    candles = load_candles(state.symbol)
    history = candles["close"].astype(float) if not candles.empty else pd.Series(dtype=float)
    prices = pd.concat([history, pd.Series([price])], ignore_index=True)

    # Only the SMA crossover is supported for paper trading for now.
    short = int(state.params.get("short_window", 20))
    long = int(state.params.get("long_window", 50))
    signal = _sma_signal(prices, short, long)

    cost_model = IndianEquityCostModel(slippage=0.0005)
    cash, qty, avg = state.cash, state.quantity, state.avg_price
    traded = False
    action = "Held position"

    if signal == "buy" and qty == 0:
        # Enter: spend all cash (minus costs) on shares at the live fill price.
        fill = cost_model.fill_price(Side.BUY, price)
        buy_qty = float(int(cash / (fill * 1.001)))   # rough headroom for charges
        if buy_qty > 0:
            charges = cost_model.charges(Side.BUY, fill, buy_qty)
            spent = buy_qty * fill + charges
            if spent <= cash:
                cash -= spent
                avg = fill
                qty = buy_qty
                traded = True
                action = f"Bought {buy_qty:.0f} @ ₹{fill:,.2f}"

    elif signal == "sell" and qty > 0:
        # Exit: sell the whole position at the live fill price.
        fill = cost_model.fill_price(Side.SELL, price)
        charges = cost_model.charges(Side.SELL, fill, qty)
        proceeds = qty * fill - charges
        cash += proceeds
        action = f"Sold {qty:.0f} @ ₹{fill:,.2f}"
        qty = 0.0
        avg = 0.0
        traded = True

    value = cash + qty * price
    return StepResult(
        price=price, signal=signal, action_taken=action,
        cash=cash, quantity=qty, avg_price=avg,
        portfolio_value=value, traded=traded,
    )