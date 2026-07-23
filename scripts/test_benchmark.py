"""Compare the SMA strategy against buy-and-hold on real RELIANCE data."""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quantlab.analytics.benchmark import compare_to_benchmark
from quantlab.data.reader import load_candles
from quantlab.engine.costs import IndianEquityCostModel
from quantlab.engine.engine import Engine
from quantlab.strategies.builtin import SmaCrossover

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")

SYMBOL = "RELIANCE.NS"
CASH = 100_000.0


def main() -> None:
    candles = load_candles(SYMBOL, start="2023-01-01", end="2024-12-31")
    if candles.empty:
        print("No data. Run scripts/run_backtest.py first to load it.")
        return

    print(f"\nSymbol : {SYMBOL}")
    print(f"Period : {candles['date'].min().date()} to {candles['date'].max().date()}")
    print(f"Candles: {len(candles)}\n")

    cost_model = IndianEquityCostModel(slippage=0.0005)
    strategy = SmaCrossover(SYMBOL, short_window=20, long_window=50)
    result = Engine(strategy, cost_model, CASH).run(candles)

    comparison = compare_to_benchmark(
        strategy_result=result,
        candles=candles,
        cost_model=cost_model,
        initial_cash=CASH,
        symbol=SYMBOL,
        strategy_name="SMA 20/50",
    )

    print("=" * 58)
    print("SIDE BY SIDE")
    print("=" * 58)
    print(comparison.table())

    print("\n" + "=" * 58)
    print("VERDICT")
    print("=" * 58)
    print(comparison.verdict())
    print()


if __name__ == "__main__":
    main()