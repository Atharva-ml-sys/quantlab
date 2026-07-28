"""Run the full validation suite and print the combined robustness verdict."""

import logging
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quantlab.analytics.metrics import compute_metrics
from quantlab.data.reader import load_candles
from quantlab.engine.costs import IndianEquityCostModel
from quantlab.engine.engine import Engine
from quantlab.strategies.builtin import SmaCrossover
from quantlab.validation.montecarlo import monte_carlo
from quantlab.validation.regimes import regime_analysis
from quantlab.validation.sensitivity import parameter_sweep
from quantlab.validation.verdict import build_verdict
from quantlab.validation.walkforward import walk_forward

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")

SYMBOL = "RELIANCE.NS"
CASH = 100_000.0
SHORT, LONG = 20, 50


def main() -> None:
    candles = load_candles(SYMBOL, start="2023-01-01", end="2024-12-31")
    if candles.empty:
        print("No data. Run scripts/run_backtest.py first.")
        return

    cost_model = IndianEquityCostModel(slippage=0.0005)

    print(f"\nFull validation suite — SMA {SHORT}/{LONG} on {SYMBOL}")
    print(f"{len(candles)} candles, {candles['date'].min().date()} to {candles['date'].max().date()}")

    # 1. Walk-forward
    grid = [(s, l) for s, l in product([10, 15, 20, 25], [40, 50, 60]) if s < l]
    wf = walk_forward(candles, SYMBOL, cost_model, CASH, grid,
                      train_size=200, test_size=80, step=80)

    # 2. Monte Carlo (on the chosen params)
    result = Engine(SmaCrossover(SYMBOL, SHORT, LONG), cost_model, CASH).run(candles)
    orig_return = compute_metrics(result.equity_curve).total_return_pct
    mc = monte_carlo(result.trades, orig_return, n_simulations=2000)

    # 3. Sensitivity
    sens = parameter_sweep(candles, SYMBOL, cost_model, CASH,
                           shorts=[5, 10, 15, 20, 25, 30], longs=[40, 50, 60, 70, 80])

    # 4. Regimes
    reg = regime_analysis(
        candles, SYMBOL,
        strategy_factory=lambda: SmaCrossover(SYMBOL, SHORT, LONG),
        cost_model=cost_model, cash=CASH, window=60,
    )

    print("\n" + "=" * 56)
    print("REGIME BREAKDOWN")
    print("=" * 56)
    print(reg.summary())

    # Combined verdict
    verdict = build_verdict(wf, mc, sens, reg)

    print("\n" + "=" * 56)
    print("ROBUSTNESS VERDICT")
    print("=" * 56)
    print(verdict.summary())
    print()


if __name__ == "__main__":
    main()