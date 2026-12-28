"""
Walk-forward analysis — the honest test for parameter overfitting.

On each fold we search a parameter grid on the TRAIN window, pick the best,
then measure how those same parameters perform on the following TEST window,
which the search never saw. Strong in-sample results that collapse out-of-
sample are the signature of overfitting; parameters that hold up across
unseen folds are the ones worth trusting.

This reuses the Phase 2 engine and Phase 3 metrics unchanged — validation is a
layer on top, not a rewrite.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import product
from typing import Callable

import pandas as pd

from quantlab.analytics.metrics import compute_metrics
from quantlab.engine.costs import CostModel
from quantlab.engine.engine import Engine
from quantlab.strategies.base import Strategy
from quantlab.strategies.builtin import SmaCrossover


@dataclass
class Fold:
    """One train/test split and its result."""

    fold_index: int
    train_start: pd.Timestamp
    train_end: pd.Timestamp
    test_start: pd.Timestamp
    test_end: pd.Timestamp
    best_params: tuple[int, ...]
    in_sample_return: float
    out_of_sample_return: float


@dataclass
class WalkForwardResult:
    """The full walk-forward run across all folds."""

    folds: list[Fold] = field(default_factory=list)

    @property
    def avg_in_sample(self) -> float:
        if not self.folds:
            return 0.0
        return sum(f.in_sample_return for f in self.folds) / len(self.folds)

    @property
    def avg_out_of_sample(self) -> float:
        if not self.folds:
            return 0.0
        return sum(f.out_of_sample_return for f in self.folds) / len(self.folds)

    @property
    def out_of_sample_win_rate(self) -> float:
        """Fraction of test folds that were profitable."""
        if not self.folds:
            return 0.0
        wins = sum(1 for f in self.folds if f.out_of_sample_return > 0)
        return wins / len(self.folds) * 100

    @property
    def degradation(self) -> float:
        """
        How much performance drops from train to test, in percentage points.

        A large positive degradation (in-sample much better than out-of-sample)
        is the classic overfitting warning.
        """
        return self.avg_in_sample - self.avg_out_of_sample

    def summary(self) -> str:
        lines = [
            f"  Folds                  : {len(self.folds)}",
            f"  Avg in-sample return   : {self.avg_in_sample:+.2f}%",
            f"  Avg out-of-sample return: {self.avg_out_of_sample:+.2f}%",
            f"  Out-of-sample win rate : {self.out_of_sample_win_rate:.0f}%",
            f"  Degradation (IS - OOS) : {self.degradation:+.2f} pp",
        ]
        if self.degradation > 15:
            lines.append("  => Large drop out-of-sample: likely overfit.")
        elif self.avg_out_of_sample > 0 and self.out_of_sample_win_rate >= 50:
            lines.append("  => Holds up out-of-sample: reasonably robust.")
        else:
            lines.append("  => Weak out-of-sample: not a dependable edge.")
        return "\n".join(lines)

    def folds_table(self) -> str:
        lines = [
            f"  {'Fold':<5} {'Params':>8}  {'In-sample':>10}  {'Out-sample':>11}",
            f"  {'-'*5} {'-'*8}  {'-'*10}  {'-'*11}",
        ]
        for f in self.folds:
            p = "/".join(str(v) for v in f.best_params) or "-"
            lines.append(
                f"  {f.fold_index:<5} {p:>8}  {f.in_sample_return:>+9.2f}%  "
                f"{f.out_of_sample_return:>+10.2f}%"
            )
        return "\n".join(lines)


def _return_pct(candles: pd.DataFrame, strategy: Strategy,
                cost_model: CostModel, cash: float) -> float:
    """Run one backtest and return its total return percentage."""
    result = Engine(strategy, cost_model, cash).run(candles)
    return compute_metrics(result.equity_curve).total_return_pct


def walk_forward(
    candles: pd.DataFrame,
    symbol: str,
    cost_model: CostModel,
    cash: float,
    param_grid: list[tuple[int, int]],
    train_size: int = 200,
    test_size: int = 80,
    step: int = 80,
    make_strategy: Callable[[dict], Strategy] | None = None,
    param_names: tuple[str, ...] = ("short_window", "long_window"),
) -> WalkForwardResult:
    """
    Run rolling walk-forward analysis.

    Args:
        candles:    full candle history, ascending by date
        param_grid: list of value tuples to search, one value per name in
                    `param_names` (default: (short, long) SMA windows)
        train_size: candles per training window
        test_size:  candles per test window (immediately after train)
        step:       how far the window rolls forward each fold
        make_strategy: builds a strategy from a {name: value} dict; raises
                    ValueError for invalid combinations, which are skipped.
                    Defaults to the SMA crossover.
        param_names: the parameter each position in a grid tuple sets

    On each fold: search param_grid on the train slice, keep the best by return,
    then evaluate those params on the test slice.
    """
    if make_strategy is None:
        make_strategy = lambda params: SmaCrossover(symbol, **params)  # noqa: E731

    def build(values: tuple[int, ...]) -> Strategy | None:
        try:
            return make_strategy(dict(zip(param_names, values)))
        except ValueError:
            return None

    # Drop combinations the strategy rejects (e.g. fast >= slow) up front.
    param_grid = [p for p in param_grid if build(p) is not None]
    if not param_grid:
        raise ValueError("walk-forward grid has no valid parameter combinations")

    candles = candles.sort_values("date").reset_index(drop=True)
    result = WalkForwardResult()

    start = 0
    fold_index = 1
    while start + train_size + test_size <= len(candles):
        train = candles.iloc[start:start + train_size].reset_index(drop=True)
        test = candles.iloc[start + train_size:start + train_size + test_size].reset_index(drop=True)

        # Search the grid on the training window.
        best_params = param_grid[0]
        best_return = float("-inf")
        for params in param_grid:
            r = _return_pct(train, build(params), cost_model, cash)
            if r > best_return:
                best_return, best_params = r, params

        # Evaluate the winner on the unseen test window.
        oos_return = _return_pct(test, build(best_params), cost_model, cash)

        result.folds.append(Fold(
            fold_index=fold_index,
            train_start=train["date"].iloc[0],
            train_end=train["date"].iloc[-1],
            test_start=test["date"].iloc[0],
            test_end=test["date"].iloc[-1],
            best_params=best_params,
            in_sample_return=best_return,
            out_of_sample_return=oos_return,
        ))

        start += step
        fold_index += 1

    return result