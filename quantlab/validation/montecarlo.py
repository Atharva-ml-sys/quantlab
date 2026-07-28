"""
Monte Carlo simulation — testing whether a result depends on trade ordering.

A backtest produces one sequence of trades and one final number. But that
sequence is just one of many the same trades could have arrived in. By
reshuffling the per-trade returns thousands of times and rebuilding the equity
path each time, we get a distribution of outcomes rather than a single point.

A tight distribution mostly above zero means the result is robust to ordering.
A wide one, or one with many losing paths, means the headline number leaned on
a lucky sequence — the same warning walk-forward gives from a different angle.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from quantlab.analytics.trades import build_round_trips
from quantlab.engine.engine import Trade


@dataclass
class MonteCarloResult:
    """Distribution of outcomes across many reshuffled trade sequences."""

    n_simulations: int
    n_trades: int
    return_median: float
    return_p5: float          # 5th percentile — a pessimistic outcome
    return_p95: float         # 95th percentile — an optimistic one
    prob_profit: float        # fraction of simulations ending in profit
    drawdown_median: float
    drawdown_p95: float       # 95th percentile of (deepest) drawdown
    original_return: float

    def summary(self) -> str:
        lines = [
            f"  Simulations            : {self.n_simulations}",
            f"  Trades reshuffled      : {self.n_trades}",
            f"  Original return        : {self.original_return:+.2f}%",
            f"  Median return          : {self.return_median:+.2f}%",
            f"  90% confidence band    : {self.return_p5:+.2f}% to {self.return_p95:+.2f}%",
            f"  Probability of profit  : {self.prob_profit:.1f}%",
            f"  Median max drawdown    : {self.drawdown_median:.2f}%",
            f"  Worst-case drawdown(p95): {self.drawdown_p95:.2f}%",
        ]
        if self.prob_profit >= 90:
            lines.append("  => Robust to ordering: profit in almost every sequence.")
        elif self.prob_profit >= 70:
            lines.append("  => Mostly robust, but some sequences lose money.")
        else:
            lines.append("  => Fragile: outcome depends heavily on trade ordering.")

        lines.append("")
        lines.append("  Note: with returns compounded multiplicatively, final")
        lines.append("  return is order-independent; the ordering signal lives")
        lines.append("  in the drawdown spread. Meaningful with 30+ trades.")
        return "\n".join(lines)


def _trade_returns(trades: list[Trade]) -> list[float]:
    """
    Extract the per-round-trip fractional return (net of costs).

    Working in returns rather than rupee P&L lets us compound a reshuffled
    sequence from any starting capital consistently.
    """
    round_trips, _ = build_round_trips(trades)
    returns = []
    for rt in round_trips:
        invested = rt.entry_price * rt.quantity
        if invested > 0:
            returns.append(rt.net_pnl / invested)
    return returns


def _simulate_path(returns: np.ndarray) -> tuple[float, float]:
    """
    Compound a sequence of returns into a final total return and the max
    drawdown along the way. Returns (total_return_pct, max_drawdown_pct).
    """
    equity = np.cumprod(1 + returns)
    final_return = (equity[-1] - 1) * 100

    running_peak = np.maximum.accumulate(equity)
    drawdowns = (equity - running_peak) / running_peak
    max_dd = drawdowns.min() * 100

    return final_return, max_dd


def monte_carlo(
    trades: list[Trade],
    original_return: float,
    n_simulations: int = 1000,
    seed: int = 42,
) -> MonteCarloResult:
    """
    Reshuffle the trade returns `n_simulations` times and summarise the spread.

    Args:
        trades:          the executed fills from a backtest
        original_return: the strategy's actual total return, for reference
        n_simulations:   how many reshuffles to run
        seed:            RNG seed for reproducibility
    """
    returns = _trade_returns(trades)
    if len(returns) < 2:
        # Nothing meaningful to reshuffle.
        return MonteCarloResult(
            n_simulations=0, n_trades=len(returns),
            return_median=original_return, return_p5=original_return,
            return_p95=original_return, prob_profit=100.0 if original_return > 0 else 0.0,
            drawdown_median=0.0, drawdown_p95=0.0, original_return=original_return,
        )

    rng = np.random.default_rng(seed)
    base = np.array(returns)

    final_returns = np.empty(n_simulations)
    max_drawdowns = np.empty(n_simulations)

    for i in range(n_simulations):
        shuffled = rng.permutation(base)
        final_returns[i], max_drawdowns[i] = _simulate_path(shuffled)

    return MonteCarloResult(
        n_simulations=n_simulations,
        n_trades=len(returns),
        return_median=float(np.median(final_returns)),
        return_p5=float(np.percentile(final_returns, 5)),
        return_p95=float(np.percentile(final_returns, 95)),
        prob_profit=float((final_returns > 0).mean() * 100),
        drawdown_median=float(np.median(max_drawdowns)),
        drawdown_p95=float(np.percentile(max_drawdowns, 5)),  # 5th pct = deepest
        original_return=original_return,
    )