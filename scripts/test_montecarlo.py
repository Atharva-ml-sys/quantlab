"""Run Monte Carlo reshuffling on the SMA strategy's real trades."""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quantlab.analytics.metrics import compute_metrics
from quantlab.data.reader import load_candles
from quantlab.engine.costs import IndianEquityCostModel
from quantlab.engine.engine import Engine
from quantlab.strategies.builtin import SmaCrossover
from quantlab.validation.montecarlo import monte_carlo

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")

SYMBOL = "RELIANCE.NS"
CASH = 100_000.0


def main() -> None:
    candles = load_candles(SYMBOL, start="2023-01-01", end="2024-12-31")
    if candles.empty:
        print("No data. Run scripts/run_backtest.py first.")
        return

    cost_model = IndianEquityCostModel(slippage=0.0005)
    strategy = SmaCrossover(SYMBOL, short_window=20, long_window=50)
    result = Engine(strategy, cost_model, CASH).run(candles)

    original_return = compute_metrics(result.equity_curve).total_return_pct

    print(f"\nMonte Carlo on {SYMBOL} — SMA 20/50")
    print(f"Actual trades: {result.n_trades}, actual return: {original_return:+.2f}%\n")

    mc = monte_carlo(result.trades, original_return, n_simulations=2000)

    print("=" * 52)
    print("MONTE CARLO SUMMARY")
    print("=" * 52)
    print(mc.summary())

    print("\n  Interpretation:")
    print("  The confidence band shows where the return lands across")
    print("  different orderings of the SAME trades. A narrow band above")
    print("  zero is robust; a wide band crossing zero is ordering-luck.")
    print()


if __name__ == "__main__":
    main()