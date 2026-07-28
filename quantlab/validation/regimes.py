"""
Regime analysis — does the strategy work in all market conditions, or only one?

A strategy that shines in a bull market and collapses in a bear one hasn't
found an edge; it has found a beta to the market that will hurt when the tide
turns. We classify each window by what buy-and-hold did in it (transparent and
interpretable — no black box) and report the strategy's performance per regime.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from quantlab.analytics.metrics import compute_metrics
from quantlab.engine.costs import CostModel
from quantlab.engine.engine import Engine
from quantlab.strategies.base import Strategy
from quantlab.strategies.builtin import BuyAndHold


@dataclass
class RegimePerformance:
    """The strategy's result within one market regime."""

    regime: str                # 'bull', 'bear', or 'sideways'
    n_windows: int
    n_candles: int
    strategy_return: float      # average strategy return across windows
    benchmark_return: float     # average buy-hold return across windows


@dataclass
class RegimeResult:
    """Strategy performance broken down by market regime."""

    performances: list[RegimePerformance] = field(default_factory=list)

    def get(self, regime: str) -> RegimePerformance | None:
        for p in self.performances:
            if p.regime == regime:
                return p
        return None

    def summary(self) -> str:
        lines = [
            f"  {'Regime':<10} {'Windows':>8} {'Strategy':>10} {'Buy&Hold':>10} {'Edge':>8}",
            f"  {'-'*10} {'-'*8} {'-'*10} {'-'*10} {'-'*8}",
        ]
        for p in self.performances:
            edge = p.strategy_return - p.benchmark_return
            lines.append(
                f"  {p.regime:<10} {p.n_windows:>8} "
                f"{p.strategy_return:>+9.2f}% {p.benchmark_return:>+9.2f}% "
                f"{edge:>+7.2f}%"
            )

        # Robustness read: does the strategy avoid disaster in every regime?
        worst = min((p.strategy_return for p in self.performances), default=0.0)
        if not self.performances:
            lines.append("  => Not enough data to classify regimes.")
        elif worst > -10:
            lines.append("  => Survives every regime without a large loss.")
        else:
            lines.append(f"  => Suffers a large loss in at least one regime ({worst:+.1f}%).")
        return "\n".join(lines)


def _classify(benchmark_return: float, bull_threshold: float = 5.0,
              bear_threshold: float = -5.0) -> str:
    """Label a window by what buy-and-hold did in it."""
    if benchmark_return >= bull_threshold:
        return "bull"
    if benchmark_return <= bear_threshold:
        return "bear"
    return "sideways"


def regime_analysis(
    candles: pd.DataFrame,
    symbol: str,
    strategy_factory,
    cost_model: CostModel,
    cash: float,
    window: int = 60,
) -> RegimeResult:
    """
    Split the history into consecutive windows, classify each by the
    benchmark's move, and average the strategy's return within each regime.

    Args:
        strategy_factory: a zero-arg callable returning a fresh Strategy, so
                          each window starts with clean strategy state.
        window: candles per window (≈ a quarter at 60).
    """
    candles = candles.sort_values("date").reset_index(drop=True)

    buckets: dict[str, dict] = {
        r: {"windows": 0, "candles": 0, "strat": [], "bench": []}
        for r in ("bull", "bear", "sideways")
    }

    for start in range(0, len(candles) - window + 1, window):
        chunk = candles.iloc[start:start + window].reset_index(drop=True)

        bench = Engine(BuyAndHold(symbol), cost_model, cash).run(chunk)
        bench_ret = compute_metrics(bench.equity_curve).total_return_pct

        strat = Engine(strategy_factory(), cost_model, cash).run(chunk)
        strat_ret = compute_metrics(strat.equity_curve).total_return_pct

        regime = _classify(bench_ret)
        b = buckets[regime]
        b["windows"] += 1
        b["candles"] += len(chunk)
        b["strat"].append(strat_ret)
        b["bench"].append(bench_ret)

    result = RegimeResult()
    for regime, b in buckets.items():
        if b["windows"] == 0:
            continue
        result.performances.append(RegimePerformance(
            regime=regime,
            n_windows=b["windows"],
            n_candles=b["candles"],
            strategy_return=sum(b["strat"]) / len(b["strat"]),
            benchmark_return=sum(b["bench"]) / len(b["bench"]),
        ))
    return result