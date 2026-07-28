"""Sweep SMA parameters and render a sensitivity heatmap."""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quantlab.data.reader import load_candles
from quantlab.engine.costs import IndianEquityCostModel
from quantlab.validation.sensitivity import parameter_sweep, plot_heatmap

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")

SYMBOL = "RELIANCE.NS"
CASH = 100_000.0
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "notebooks"


def main() -> None:
    candles = load_candles(SYMBOL, start="2023-01-01", end="2024-12-31")
    if candles.empty:
        print("No data. Run scripts/run_backtest.py first.")
        return

    shorts = [5, 10, 15, 20, 25, 30]
    longs = [40, 50, 60, 70, 80]

    print(f"\nParameter sweep on {SYMBOL}: {len(shorts)}x{len(longs)} grid")
    print(f"({len(candles)} candles)\n")

    cost_model = IndianEquityCostModel(slippage=0.0005)
    result = parameter_sweep(candles, SYMBOL, cost_model, CASH, shorts, longs)

    print("=" * 56)
    print("RETURN SURFACE (total return % per SMA combination)")
    print("=" * 56)
    print(result.text_grid())

    print("\n" + "=" * 56)
    print("SENSITIVITY SUMMARY")
    print("=" * 56)
    print(result.summary())

    path = OUTPUT_DIR / "sensitivity_reliance.png"
    plot_heatmap(result, f"{SYMBOL} — SMA parameter sensitivity", path)
    print(f"\n  Heatmap saved -> {path}\n")


if __name__ == "__main__":
    main()