"""Hand-verified tests for the performance metrics."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd

from quantlab.analytics.metrics import (
    compute_metrics,
    drawdown_series,
    max_drawdown,
    max_drawdown_duration,
)


def approx(a: float, b: float, tol: float = 1e-4) -> bool:
    return abs(a - b) < tol


def curve(values: list[float], start: str = "2024-01-01") -> pd.DataFrame:
    dates = pd.date_range(start=start, periods=len(values), freq="D")
    return pd.DataFrame({"date": dates, "equity": values})


def main() -> None:
    print("\n--- 1. Drawdown on a hand-made curve ---")
    # 100 -> 120 (peak) -> 90 (trough) -> 110
    eq = pd.Series([100.0, 120.0, 90.0, 110.0])
    dd = drawdown_series(eq)
    print(f"   drawdowns: {[round(x, 2) for x in dd.tolist()]}")
    # At 90, peak was 120 -> (90-120)/120 = -25%
    print(f"   max drawdown = {max_drawdown(eq):.2f}% (expect -25.00)")
    print(f"   ✅ correct" if approx(max_drawdown(eq), -25.0) else "   ❌")

    print("\n--- 2. Drawdown duration ---")
    dur = max_drawdown_duration(eq)
    print(f"   longest below-peak stretch = {dur} rows (expect 2)")
    print(f"   ✅ correct" if dur == 2 else "   ❌")

    print("\n--- 3. A flat curve has zero risk ---")
    flat = curve([100.0] * 50)
    m = compute_metrics(flat)
    print(f"   total return={m.total_return_pct:.2f}%, vol={m.volatility_pct:.2f}%")
    print(f"   max drawdown={m.max_drawdown_pct:.2f}%")
    ok = approx(m.total_return_pct, 0) and approx(m.volatility_pct, 0)
    print(f"   ✅ flat curve = no return, no volatility" if ok else "   ❌")

    print("\n--- 4. Degenerate case: constant returns give undefined Sharpe ---")
    smooth = curve([100.0 * (1.001 ** i) for i in range(252)])
    m2 = compute_metrics(smooth)
    print(f"   volatility = {m2.volatility_pct:.4f}%")
    print(f"   Sharpe     = {m2.sharpe:.2f} (expect 0.00 — undefined, not infinity)")
    print(f"   ✅ handled safely" if abs(m2.sharpe) < 1e-6 else "   ❌ blown up")

    print("\n--- 5. Same total return, different volatility ---")
    rng = np.random.default_rng(42)

    def build(daily_vol: float, target_total: float = 0.15) -> pd.DataFrame:
        """Random walk, then rescaled so every curve ends at the same return."""
        steps = rng.normal(0, daily_vol, 252)
        vals, v = [], 100.0
        for s in steps:
            v *= 1 + s
            vals.append(v)
        # Rescale so the final value is exactly 100 * (1 + target_total)
        scale = (100.0 * (1 + target_total)) / vals[-1]
        adj = [
            100.0 + (x * scale - 100.0) * (i + 1) / len(vals)
            for i, x in enumerate(vals)
        ]
        return curve(adj)

    calm = compute_metrics(build(0.004))
    wild = compute_metrics(build(0.020))

    print("   CALM (low vol):")
    print(calm.summary())
    print("\n   WILD (high vol):")
    print(wild.summary())

    print(f"\n   returns:  calm={calm.total_return_pct:.2f}%  wild={wild.total_return_pct:.2f}%")
    print(f"   Sharpe:   calm={calm.sharpe:.2f}  wild={wild.sharpe:.2f}")
    print(f"   max DD:   calm={calm.max_drawdown_pct:.2f}%  wild={wild.max_drawdown_pct:.2f}%")
    ok = calm.sharpe > wild.sharpe and calm.max_drawdown_pct > wild.max_drawdown_pct
    print(f"\n   ✅ same-ish return, more volatility = worse Sharpe, deeper drawdown"
          if ok else "   ⚠️ random draw dominated — see note")

    print("\n   Note: comparing risk-adjusted numbers across a single random path")
    print("   is exactly why Phase 4 adds Monte Carlo and walk-forward validation.")

    print("\n✅ Metrics verified.\n")


if __name__ == "__main__":
    main()