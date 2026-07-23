"""Generate the complete tearsheet — text report plus charts — for a strategy."""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quantlab.analytics.benchmark import compare_to_benchmark, run_benchmark
from quantlab.analytics.tearsheet import plot_tearsheet, print_tearsheet
from quantlab.data.reader import load_candles
from quantlab.engine.costs import IndianEquityCostModel
from quantlab.engine.engine import Engine
from quantlab.strategies.builtin import SmaCrossover

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")

SYMBOL = "RELIANCE.NS"
CASH = 100_000.0
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "notebooks"


def main() -> None:
    candles = load_candles(SYMBOL, start="2023-01-01", end="2024-12-31")
    if candles.empty:
        print("No data. Run scripts/run_backtest.py first.")
        return

    period = f"{candles['date'].min().date()} to {candles['date'].max().date()}"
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

    print_tearsheet(comparison, SYMBOL, period)

    # Re-run the benchmark to get its equity curve for the chart.
    benchmark = run_benchmark(candles, cost_model, CASH, SYMBOL)

    path = plot_tearsheet(
        strategy_equity=result.equity_curve,
        benchmark_equity=benchmark.equity_curve,
        title=f"{SYMBOL} — SMA 20/50 vs buy & hold",
        output_path=OUTPUT_DIR / "tearsheet_reliance_sma.png",
        strategy_label="SMA 20/50",
    )
    print(f"\n  Chart saved -> {path}\n")


if __name__ == "__main__":
    main()