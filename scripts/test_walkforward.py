"""Run walk-forward analysis on real RELIANCE data."""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from itertools import product

from quantlab.data.reader import load_candles
from quantlab.engine.costs import IndianEquityCostModel
from quantlab.validation.walkforward import walk_forward

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")

SYMBOL = "RELIANCE.NS"
CASH = 100_000.0


def main() -> None:
    candles = load_candles(SYMBOL, start="2023-01-01", end="2024-12-31")
    if candles.empty:
        print("No data. Run scripts/run_backtest.py first.")
        return

    print(f"\nWalk-forward on {SYMBOL}: {len(candles)} candles")
    print(f"Period: {candles['date'].min().date()} to {candles['date'].max().date()}\n")

    # A small grid of SMA combinations to search on each training window.
    shorts = [10, 15, 20, 25]
    longs = [40, 50, 60]
    param_grid = [(s, l) for s, l in product(shorts, longs) if s < l]
    print(f"Searching {len(param_grid)} parameter combinations per fold.\n")

    cost_model = IndianEquityCostModel(slippage=0.0005)
    result = walk_forward(
        candles=candles, symbol=SYMBOL, cost_model=cost_model, cash=CASH,
        param_grid=param_grid, train_size=200, test_size=80, step=80,
    )

    print("=" * 48)
    print("PER-FOLD RESULTS")
    print("=" * 48)
    print(result.folds_table())

    print("\n" + "=" * 48)
    print("WALK-FORWARD SUMMARY")
    print("=" * 48)
    print(result.summary())
    print()


if __name__ == "__main__":
    main()