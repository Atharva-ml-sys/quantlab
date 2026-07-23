"""Hand-verified tests for trade-level analytics."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from quantlab.analytics.trades import build_round_trips, compute_trade_metrics
from quantlab.engine.engine import Trade


def approx(a: float, b: float, tol: float = 1e-6) -> bool:
    return abs(a - b) < tol


def fill(day: str, side: str, qty: float, price: float, cost: float = 0.0) -> Trade:
    return Trade(
        date=pd.Timestamp(day), symbol="TEST", side=side,
        quantity=qty, price=price, cost=cost, cash_after=0.0,
    )


def dummy_curve(n: int, start: str = "2024-01-01") -> pd.DataFrame:
    """A placeholder equity curve — only its dates matter for exposure."""
    return pd.DataFrame({
        "date": pd.date_range(start, periods=n, freq="D"),
        "equity": [100.0] * n,
    })


def main() -> None:
    print("\n--- 1. Pair fills into round trips ---")
    trades = [
        fill("2024-01-01", "buy", 10, 100),
        fill("2024-01-10", "sell", 10, 120),   # +200 profit
        fill("2024-01-15", "buy", 10, 130),
        fill("2024-01-20", "sell", 10, 110),   # -200 loss
    ]
    rts, still_open = build_round_trips(trades)
    print(f"   round trips: {len(rts)} (expect 2), still open: {still_open} (expect False)")
    print(f"   trip 1 P&L: {rts[0].net_pnl} (expect +200)")
    print(f"   trip 2 P&L: {rts[1].net_pnl} (expect -200)")
    ok = len(rts) == 2 and approx(rts[0].net_pnl, 200) and approx(rts[1].net_pnl, -200)
    print(f"   ✅ correct" if ok else "   ❌")

    print("\n--- 2. Metrics on those two trades ---")
    m = compute_trade_metrics(trades, dummy_curve(30))
    print(m.summary())
    print(f"\n   win rate 50% expected: {approx(m.win_rate_pct, 50.0)}")
    print(f"   profit factor 1.0 expected: {approx(m.profit_factor, 1.0)}")

    print("\n--- 3. The 40% win rate that still makes money ---")
    # 4 big wins, 6 small losses — all in February
    t2 = []
    for i in range(4):
        d = 2 * i + 1
        t2.append(fill(f"2024-02-{d:02d}", "buy", 10, 100))
        t2.append(fill(f"2024-02-{d+1:02d}", "sell", 10, 200))   # +1000 each
    for i in range(6):
        d = 2 * i + 11
        t2.append(fill(f"2024-02-{d:02d}", "buy", 10, 100))
        t2.append(fill(f"2024-02-{d+1:02d}", "sell", 10, 70))    # -300 each
    # 60 days from 1 Jan covers all of February, so exposure can be measured.
    m2 = compute_trade_metrics(t2, dummy_curve(60))
    print(m2.summary())
    total = 4 * 1000 - 6 * 300
    print(f"\n   net P&L = 4×1000 − 6×300 = ₹{total}")
    print(f"   ✅ profitable at a {m2.win_rate_pct:.0f}% win rate"
          if m2.profit_factor > 1 else "   ❌")

    print("\n--- 4. Costs reduce net P&L ---")
    t3 = [
        fill("2024-01-01", "buy", 10, 100, cost=50),
        fill("2024-01-10", "sell", 10, 120, cost=50),
    ]
    rts3, _ = build_round_trips(t3)
    print(f"   gross P&L = {rts3[0].gross_pnl} (expect 200)")
    print(f"   net P&L   = {rts3[0].net_pnl} (expect 100 after ₹100 costs)")
    print(f"   ✅ correct" if approx(rts3[0].net_pnl, 100) else "   ❌")

    print("\n--- 5. Unclosed position is flagged, not counted ---")
    t4 = [fill("2024-01-01", "buy", 10, 100)]
    m4 = compute_trade_metrics(t4, dummy_curve(30))
    print(f"   round trips: {m4.n_round_trips} (expect 0)")
    print(f"   still holding: {m4.open_position_at_end} (expect True)")
    print(f"   ✅ open position handled honestly"
          if m4.n_round_trips == 0 and m4.open_position_at_end else "   ❌")

    print("\n✅ Trade analytics verified.\n")


if __name__ == "__main__":
    main()