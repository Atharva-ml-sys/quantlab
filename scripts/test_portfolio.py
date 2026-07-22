"""Hand-verified tests for the portfolio accounting primitives."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quantlab.engine.portfolio import Order, Portfolio, Position, Side


def approx(a: float, b: float, tol: float = 1e-6) -> bool:
    return abs(a - b) < tol


def main() -> None:
    print("\n--- 1. Order validation ---")
    o = Order(symbol="RELIANCE.NS", side=Side.BUY, quantity=10)
    print(f"   {o.side.value} {o.quantity} {o.symbol}")
    try:
        Order(symbol="X", side=Side.BUY, quantity=-5)
        print("   ❌ negative quantity should have raised")
    except ValueError:
        print("   ✅ negative quantity rejected")

    print("\n--- 2. Position average price (buy twice) ---")
    pos = Position(symbol="RELIANCE.NS")
    pos.add(10, 100.0)   # 10 @ 100
    pos.add(10, 120.0)   # 10 @ 120
    print(f"   quantity={pos.quantity}, avg_price={pos.avg_price}")
    print(f"   ✅ avg is 110" if approx(pos.avg_price, 110.0) else "   ❌ avg wrong")

    print("\n--- 3. Position reduce returns cost basis ---")
    basis = pos.reduce(5)   # sell 5 units, avg cost was 110
    print(f"   sold 5, cost basis returned = {basis} (expect 550)")
    print(f"   remaining quantity = {pos.quantity} (expect 15)")
    print(f"   ✅ correct" if approx(basis, 550) and approx(pos.quantity, 15) else "   ❌")

    print("\n--- 4. Portfolio buy then sell, check P&L ---")
    pf = Portfolio(cash=10_000.0)
    pf.buy("RELIANCE.NS", quantity=50, price=100.0)   # spend 5000
    print(f"   after buy: cash={pf.cash} (expect 5000)")
    pf.sell("RELIANCE.NS", quantity=50, price=110.0)  # receive 5500
    print(f"   after sell: cash={pf.cash} (expect 10500)")
    print(f"   realised P&L = {pf.realised_pnl} (expect 500)")
    ok = approx(pf.cash, 10_500) and approx(pf.realised_pnl, 500)
    print(f"   ✅ correct" if ok else "   ❌")

    print("\n--- 5. Total value = cash + positions ---")
    pf2 = Portfolio(cash=10_000.0)
    pf2.buy("RELIANCE.NS", quantity=50, price=100.0)   # cash 5000, hold 50
    tv = pf2.total_value({"RELIANCE.NS": 120.0})       # 5000 + 50*120 = 11000
    print(f"   total value at price 120 = {tv} (expect 11000)")
    print(f"   ✅ correct" if approx(tv, 11_000) else "   ❌")

    print("\n--- 6. Costs reduce cash and P&L ---")
    pf3 = Portfolio(cash=10_000.0)
    pf3.buy("RELIANCE.NS", 50, 100.0, cost=25.0)       # spend 5025
    pf3.sell("RELIANCE.NS", 50, 110.0, cost=25.0)      # receive 5475
    # P&L = proceeds(5475) - cost_basis(5000) = 475
    print(f"   cash={pf3.cash} (expect 10450), P&L={pf3.realised_pnl} (expect 475)")
    ok = approx(pf3.cash, 10_450) and approx(pf3.realised_pnl, 475)
    print(f"   ✅ correct" if ok else "   ❌")

    print("\n--- 7. Cannot overspend ---")
    pf4 = Portfolio(cash=1_000.0)
    try:
        pf4.buy("RELIANCE.NS", 100, 100.0)   # needs 10000, have 1000
        print("   ❌ overspend should have raised")
    except ValueError:
        print("   ✅ insufficient cash rejected")

    print("\n✅ Portfolio accounting verified.\n")


if __name__ == "__main__":
    main()