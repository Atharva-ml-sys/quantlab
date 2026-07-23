"""
Benchmark comparison — the question that actually matters.

Absolute metrics tell you what a strategy did. This module tells you whether
it was worth doing at all: a strategy returning 15% while simply holding the
same stock returned 20% has destroyed value, however good its Sharpe looks in
isolation.

The benchmark here is buy-and-hold on the same symbol over the same period,
run through the same engine and cost model — an apples-to-apples comparison,
not a hand-computed shortcut.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from quantlab.analytics.metrics import PerformanceMetrics, compute_metrics
from quantlab.analytics.trades import TradeMetrics, compute_trade_metrics
from quantlab.engine.costs import CostModel
from quantlab.engine.engine import BacktestResult, Engine
from quantlab.strategies.builtin import BuyAndHold


@dataclass
class Comparison:
    """Strategy versus benchmark, side by side."""

    strategy_name: str
    strategy_metrics: PerformanceMetrics
    strategy_trades: TradeMetrics
    benchmark_metrics: PerformanceMetrics
    benchmark_trades: TradeMetrics

    @property
    def alpha_pct(self) -> float:
        """Excess total return over the benchmark, in percentage points."""
        return (
            self.strategy_metrics.total_return_pct
            - self.benchmark_metrics.total_return_pct
        )

    @property
    def sharpe_delta(self) -> float:
        return self.strategy_metrics.sharpe - self.benchmark_metrics.sharpe

    @property
    def drawdown_delta(self) -> float:
        """
        Positive means the strategy suffered a shallower drawdown than the
        benchmark (drawdowns are negative, so strategy − benchmark > 0 is good).
        """
        return (
            self.strategy_metrics.max_drawdown_pct
            - self.benchmark_metrics.max_drawdown_pct
        )

    @property
    def beats_benchmark(self) -> bool:
        return self.alpha_pct > 0

    def table(self) -> str:
        """A side-by-side comparison table."""
        s, b = self.strategy_metrics, self.benchmark_metrics
        st, bt = self.strategy_trades, self.benchmark_trades

        rows = [
            ("Total return",     f"{s.total_return_pct:+.2f}%",  f"{b.total_return_pct:+.2f}%"),
            ("CAGR",             f"{s.cagr_pct:+.2f}%",          f"{b.cagr_pct:+.2f}%"),
            ("Volatility",       f"{s.volatility_pct:.2f}%",     f"{b.volatility_pct:.2f}%"),
            ("Sharpe",           f"{s.sharpe:.2f}",              f"{b.sharpe:.2f}"),
            ("Sortino",          f"{s.sortino:.2f}",             f"{b.sortino:.2f}"),
            ("Max drawdown",     f"{s.max_drawdown_pct:.2f}%",   f"{b.max_drawdown_pct:.2f}%"),
            ("Drawdown days",    f"{s.max_drawdown_duration_days}", f"{b.max_drawdown_duration_days}"),
            ("Round trips",      f"{st.n_round_trips}",          f"{bt.n_round_trips}"),
            ("Win rate",         f"{st.win_rate_pct:.1f}%",      f"{bt.win_rate_pct:.1f}%"),
            ("Time in market",   f"{st.exposure_pct:.1f}%",      f"{bt.exposure_pct:.1f}%"),
            ("Costs paid",       f"₹{st.total_costs:,.0f}",      f"₹{bt.total_costs:,.0f}"),
        ]

        width = 20
        lines = [
            f"  {'Metric':<{width}} {self.strategy_name:>14}   {'Buy & hold':>14}",
            f"  {'-' * width} {'-' * 14}   {'-' * 14}",
        ]
        for label, strat, bench in rows:
            lines.append(f"  {label:<{width}} {strat:>14}   {bench:>14}")
        return "\n".join(lines)

    def verdict(self) -> str:
        """A plain-language read of whether the strategy earned its keep."""
        lines = [
            f"  Alpha (excess return) : {self.alpha_pct:+.2f} pp",
            f"  Sharpe difference     : {self.sharpe_delta:+.2f}",
            f"  Drawdown difference   : {self.drawdown_delta:+.2f} pp"
            f" ({'shallower' if self.drawdown_delta > 0 else 'deeper'} than benchmark)",
        ]

        if self.beats_benchmark and self.sharpe_delta > 0:
            lines.append("  => Beat buy-and-hold on both return and risk-adjusted return.")
        elif self.beats_benchmark:
            lines.append("  => Higher return than buy-and-hold, but not better risk-adjusted.")
        else:
            lines.append("  => Did NOT beat buy-and-hold. Holding the asset was simpler and better.")

        lines.append("  Note: one period is not evidence of edge. Phase 4 tests robustness.")
        return "\n".join(lines)


def run_benchmark(
    candles: pd.DataFrame,
    cost_model: CostModel,
    initial_cash: float,
    symbol: str,
) -> BacktestResult:
    """Run buy-and-hold through the same engine, for a fair comparison."""
    return Engine(BuyAndHold(symbol), cost_model, initial_cash).run(candles)


def compare_to_benchmark(
    strategy_result: BacktestResult,
    candles: pd.DataFrame,
    cost_model: CostModel,
    initial_cash: float,
    symbol: str,
    strategy_name: str = "Strategy",
) -> Comparison:
    """
    Compute the full side-by-side comparison of a strategy against buy-and-hold.

    The benchmark is run here rather than passed in, so it always uses the same
    candles, cash and cost model as the strategy — removing a common source of
    unfair comparisons.
    """
    benchmark_result = run_benchmark(candles, cost_model, initial_cash, symbol)

    return Comparison(
        strategy_name=strategy_name,
        strategy_metrics=compute_metrics(strategy_result.equity_curve),
        strategy_trades=compute_trade_metrics(
            strategy_result.trades, strategy_result.equity_curve
        ),
        benchmark_metrics=compute_metrics(benchmark_result.equity_curve),
        benchmark_trades=compute_trade_metrics(
            benchmark_result.trades, benchmark_result.equity_curve
        ),
    )