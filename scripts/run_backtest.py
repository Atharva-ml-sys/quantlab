"""Run the first real backtest: buy-and-hold vs SMA crossover on RELIANCE."""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quantlab.data.loader import load_symbol
from quantlab.data.reader import load_candles
from quantlab.engine.costs import IndianEquityCostModel, ZeroCostModel
from quantlab.engine.engine import Engine
from quantlab.strategies.builtin import BuyAndHold, SmaCrossover

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def ensure_data() -> None:
    """Load a longer RELIANCE history so SMAs have room to work."""
    df = load_candles("RELIANCE.NS", start="2023-01-01", end="2024-12-31")
    if len(df) < 200:
        print("Loading 2 years of RELIANCE data (first run)...")
        load_symbol(
            "RELIANCE.NS", start="2023-01-01", end="2024-12-31",
            name="Reliance Industries Ltd", exchange="NSE", asset_type="equity",
        )


def main() -> None:
    ensure_data()
    candles = load_candles("RELIANCE.NS", start="2023-01-01", end="2024-12-31")
    print(f"\nBacktesting on {len(candles)} candles "
          f"({candles['date'].min().date()} to {candles['date'].max().date()})\n")

    CASH = 100_000.0

    print("=" * 55)
    print("1. BUY & HOLD (zero costs) — the baseline")
    print("=" * 55)
    r1 = Engine(BuyAndHold("RELIANCE.NS"), ZeroCostModel(), CASH).run(candles)
    print(f"   final equity: ₹{r1.final_equity:,.2f}")
    print(f"   total return: {r1.total_return_pct:+.2f}%")
    print(f"   trades:       {r1.n_trades}")

    print("\n" + "=" * 55)
    print("2. SMA CROSSOVER (zero costs) — pure strategy signal")
    print("=" * 55)
    r2 = Engine(
        SmaCrossover("RELIANCE.NS", short_window=20, long_window=50),
        ZeroCostModel(), CASH,
    ).run(candles)
    print(f"   final equity: ₹{r2.final_equity:,.2f}")
    print(f"   total return: {r2.total_return_pct:+.2f}%")
    print(f"   trades:       {r2.n_trades}")

    print("\n" + "=" * 55)
    print("3. SMA CROSSOVER (real Indian costs) — the honest number")
    print("=" * 55)
    r3 = Engine(
        SmaCrossover("RELIANCE.NS", short_window=20, long_window=50),
        IndianEquityCostModel(slippage=0.0005), CASH,
    ).run(candles)
    print(f"   final equity: ₹{r3.final_equity:,.2f}")
    print(f"   total return: {r3.total_return_pct:+.2f}%")
    print(f"   trades:       {r3.n_trades}")
    total_costs = sum(t.cost for t in r3.trades)
    print(f"   total costs paid: ₹{total_costs:,.2f}")

    print("\n" + "=" * 55)
    print("VERDICT")
    print("=" * 55)
    print(f"   Buy & Hold:          {r1.total_return_pct:+.2f}%")
    print(f"   SMA (no costs):      {r2.total_return_pct:+.2f}%")
    print(f"   SMA (real costs):    {r3.total_return_pct:+.2f}%")
    print(f"\n   Cost drag on SMA: {r2.total_return_pct - r3.total_return_pct:.2f} "
          f"percentage points\n")


if __name__ == "__main__":
    main()