"""Focused test: prove SMA crossover fires a buy then a sell on a clear cross."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from quantlab.engine.portfolio import Side
from quantlab.strategies.builtin import SmaCrossover


def candle(close: float) -> pd.Series:
    return pd.Series({"close": close})


def main() -> None:
    sma = SmaCrossover("RELIANCE.NS", short_window=2, long_window=4)

    # A clear V-shape: fall hard, then rip up, then fall again.
    # This forces the short SMA to cross the long SMA in both directions.
    prices = [100, 90, 80, 70, 60, 80, 100, 120, 140, 120, 100, 80, 60, 50]

    print("  price -> short_sma / long_sma -> action")
    held = 0.0
    buys, sells = 0, 0
    for p in prices:
        o = sma.on_candle(candle(p), held_quantity=held)
        s = sma._sma(2)
        l = sma._sma(4)
        s_str = f"{s:.1f}" if s else "  -"
        l_str = f"{l:.1f}" if l else "  -"
        action = o.side.value.upper() if o else "hold"
        if o and o.side == Side.BUY:
            held, buys = 10.0, buys + 1
        elif o and o.side == Side.SELL:
            held, sells = 0.0, sells + 1
        marker = "  <==" if action != "HOLD" else ""
        print(f"    {p:5} -> {s_str:>5} / {l_str:>5} -> {action}{marker}")

    print(f"\n  total buys={buys}, sells={sells}")
    ok = buys >= 1 and sells >= 1
    print(f"  ✅ crossover fires both directions" if ok else "  ❌ still not crossing")


if __name__ == "__main__":
    main()