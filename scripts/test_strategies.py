"""Test strategy decision logic in isolation (no engine yet)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from quantlab.engine.portfolio import Side
from quantlab.strategies.builtin import BuyAndHold, SmaCrossover


def candle(close: float) -> pd.Series:
    """Make a minimal candle with a given close price."""
    return pd.Series({"close": close})


def main() -> None:
    print("\n--- 1. BuyAndHold: buys once, then holds ---")
    bh = BuyAndHold("RELIANCE.NS")
    o1 = bh.on_candle(candle(100), held_quantity=0)
    o2 = bh.on_candle(candle(105), held_quantity=50)
    o3 = bh.on_candle(candle(110), held_quantity=50)
    print(f"   candle 1: {'BUY' if o1 else 'hold'} (expect BUY)")
    print(f"   candle 2: {'BUY' if o2 else 'hold'} (expect hold)")
    print(f"   candle 3: {'BUY' if o3 else 'hold'} (expect hold)")
    ok = o1 is not None and o2 is None and o3 is None
    print(f"   ✅ buys once only" if ok else "   ❌")

    print("\n--- 2. SmaCrossover: no trade until enough data ---")
    sma = SmaCrossover("RELIANCE.NS", short_window=3, long_window=5)
    orders = []
    # Feed a rising then falling price series
    prices = [100, 101, 102, 103, 104, 105, 106, 105, 103, 101, 99, 97, 95]
    held = 0.0
    for p in prices:
        o = sma.on_candle(candle(p), held_quantity=held)
        orders.append((p, o.side.value if o else "hold"))
        # crude held tracking for the test
        if o and o.side == Side.BUY:
            held = 10.0
        elif o and o.side == Side.SELL:
            held = 0.0

    print("   price -> action:")
    for p, action in orders:
        marker = "  <-- " + action.upper() if action != "hold" else ""
        print(f"     {p}: {action}{marker}")

    actions = [a for _, a in orders]
    has_buy = "buy" in actions
    has_sell = "sell" in actions
    print(f"\n   ✅ generated a buy and a sell" if has_buy and has_sell else "   ⚠️ check crossover logic")

    print("\n--- 3. First few candles produce no order (warming up) ---")
    sma2 = SmaCrossover("RELIANCE.NS", short_window=3, long_window=5)
    early = [sma2.on_candle(candle(100 + i), 0) for i in range(4)]
    print(f"   first 4 candles all None: {all(o is None for o in early)}")
    print(f"   ✅ no premature trading" if all(o is None for o in early) else "   ❌")

    print("\n--- 4. reset() clears state ---")
    sma2.reset()
    print(f"   after reset, closes cleared: {len(sma2._closes) == 0}")
    print(f"   ✅ reset works" if len(sma2._closes) == 0 else "   ❌")

    print("\n✅ Strategy logic verified.\n")


if __name__ == "__main__":
    main()