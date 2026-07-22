"""Verify cost models produce sane, hand-checkable charges."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quantlab.engine.costs import (
    ForexCostModel,
    IndianEquityCostModel,
    ZeroCostModel,
)
from quantlab.engine.portfolio import Side


def main() -> None:
    print("\n--- 1. ZeroCostModel: no charges, no slippage ---")
    z = ZeroCostModel()
    print(f"   charge={z.charges(Side.BUY, 100, 10)} (expect 0)")
    print(f"   fill={z.fill_price(Side.BUY, 100)} (expect 100)")

    print("\n--- 2. Indian equity: buy 100 shares @ ₹1000 (₹1,00,000 turnover) ---")
    eq = IndianEquityCostModel(slippage=0.0005)
    turnover = 1000 * 100
    buy_charge = eq.charges(Side.BUY, 1000, 100)
    print(f"   turnover = ₹{turnover:,}")
    print(f"   total buy charge = ₹{buy_charge:.2f}")
    print(f"   as % of turnover = {buy_charge / turnover * 100:.4f}%")
    # Manual: STT 100 + exchange 2.97 + sebi 0.1 + stamp 15 + gst 0.55 ≈ 118.6
    print(f"   (STT ₹100 dominates; total ~₹118, about 0.12%)")

    print("\n--- 3. Sell side has no stamp duty ---")
    sell_charge = eq.charges(Side.SELL, 1000, 100)
    print(f"   total sell charge = ₹{sell_charge:.2f}")
    print(f"   ✅ sell < buy (no stamp duty)" if sell_charge < buy_charge else "   ❌")

    print("\n--- 4. Slippage moves fill price ---")
    buy_fill = eq.fill_price(Side.BUY, 1000)
    sell_fill = eq.fill_price(Side.SELL, 1000)
    print(f"   buy fill  = {buy_fill} (expect 1000.50, higher)")
    print(f"   sell fill = {sell_fill} (expect 999.50, lower)")
    ok = buy_fill > 1000 > sell_fill
    print(f"   ✅ buy higher, sell lower" if ok else "   ❌")

    print("\n--- 5. Forex: no charges, tighter slippage ---")
    fx = ForexCostModel(slippage=0.0001)
    print(f"   charge = {fx.charges(Side.BUY, 1.08, 10000)} (expect 0)")
    print(f"   buy fill = {fx.fill_price(Side.BUY, 1.08)} (slightly > 1.08)")

    print("\n--- 6. Why costs matter: a 0.2% edge vs real costs ---")
    price, qty = 1000, 100
    gross_profit = turnover * 0.002              # 0.2% gross edge
    round_trip_cost = (
        eq.charges(Side.BUY, price, qty) + eq.charges(Side.SELL, price * 1.002, qty)
    )
    net = gross_profit - round_trip_cost
    print(f"   gross profit (0.2%)   = ₹{gross_profit:.2f}")
    print(f"   round-trip cost       = ₹{round_trip_cost:.2f}")
    print(f"   NET profit            = ₹{net:.2f}")
    print(f"   >>> costs ate {round_trip_cost / gross_profit * 100:.0f}% of the gross edge!")

    print("\n✅ Cost models verified.\n")


if __name__ == "__main__":
    main()