"""
Check the RSI, MACD and Bollinger strategies' indicator maths against
independent pandas implementations, on real RELIANCE closes, and that each
strategy emits both buys and sells.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd

from quantlab.data.reader import load_candles
from quantlab.engine.portfolio import Side
from quantlab.strategies.builtin import BollingerReversion, MacdCrossover, RsiReversion

SYMBOL = "RELIANCE.NS"
TOL = 1e-8


def candle(close: float) -> pd.Series:
    return pd.Series({"close": close})


def check(label: str, ours: list[float], ref: pd.Series) -> bool:
    ours_s = pd.Series(ours, index=ref.index, dtype=float)
    mask = ours_s.notna() & ref.notna()
    same_warmup = (ours_s.notna() == ref.notna()).all()
    max_err = float((ours_s[mask] - ref[mask]).abs().max())
    ok = same_warmup and max_err < TOL
    print(f"   {label:<28} max |diff| = {max_err:.2e}, warm-up aligned: {same_warmup}"
          f"  {'✅' if ok else '❌'}")
    return ok


def rsi_reference(close: pd.Series, p: int) -> pd.Series:
    """Wilder RSI: SMA seed over the first p changes, then alpha = 1/p smoothing."""
    delta = close.diff()
    gain, loss = delta.clip(lower=0), -delta.clip(upper=0)

    def wilder(x: pd.Series) -> pd.Series:
        seeded = pd.concat([pd.Series([x.iloc[1:p + 1].mean()], index=[x.index[p]]),
                            x.iloc[p + 1:]])
        return seeded.ewm(alpha=1 / p, adjust=False).mean().reindex(x.index)

    ag, al = wilder(gain), wilder(loss)
    return 100 - 100 / (1 + ag / al)


def run_signals(strategy, closes: pd.Series) -> list[str]:
    held, sides = 0.0, []
    for c in closes:
        o = strategy.on_candle(candle(c), held)
        if o is not None:
            sides.append(o.side.value)
            held = 10.0 if o.side == Side.BUY else 0.0
    return sides


def main() -> None:
    close = load_candles(SYMBOL)["close"].astype(float).reset_index(drop=True)
    print(f"\n{SYMBOL}: {len(close)} closes\n")
    results = []

    print("--- 1. RSI (Wilder, period 14) vs pandas ---")
    rsi = RsiReversion(SYMBOL, period=14)
    ours = [rsi._update_rsi(c) for c in close]
    results.append(check("RSI", [np.nan if v is None else v for v in ours],
                         rsi_reference(close, 14)))

    print("\n--- 2. MACD (12/26/9) vs pandas ewm(adjust=False) ---")
    macd = MacdCrossover(SYMBOL)
    m_vals, s_vals = [], []
    for c in close:
        macd.on_candle(candle(c), 0.0)
        m_vals.append(macd._ema_fast - macd._ema_slow)
        s_vals.append(macd._ema_signal)
    ref_macd = close.ewm(span=12, adjust=False).mean() - close.ewm(span=26, adjust=False).mean()
    ref_sig = ref_macd.ewm(span=9, adjust=False).mean()
    results.append(check("MACD line", m_vals, ref_macd))
    results.append(check("Signal line", s_vals, ref_sig))

    print("\n--- 3. Bollinger (20, 2σ) vs pandas rolling, population std ---")
    bb = BollingerReversion(SYMBOL)
    mids, lows = [], []
    for c in close:
        bb._closes.append(c)
        bands = bb._bands()
        mids.append(np.nan if bands is None else bands[0])
        lows.append(np.nan if bands is None else bands[1])
    ref_mid = close.rolling(20).mean()
    ref_low = ref_mid - 2 * close.rolling(20).std(ddof=0)
    results.append(check("Middle band", mids, ref_mid))
    results.append(check("Lower band", lows, ref_low))

    print("\n--- 4. Each strategy trades both ways, alternating buy/sell ---")
    for strat in (RsiReversion(SYMBOL), MacdCrossover(SYMBOL), BollingerReversion(SYMBOL)):
        sides = run_signals(strat, close)
        alternating = all(a != b for a, b in zip(sides, sides[1:])) and sides[:1] == ["buy"]
        ok = "buy" in sides and "sell" in sides and alternating
        print(f"   {type(strat).__name__:<20} {sides.count('buy'):>3} buys, "
              f"{sides.count('sell'):>3} sells, alternating: {alternating}  {'✅' if ok else '❌'}")
        results.append(ok)

    print("\n--- 5. reset() restores a clean slate (identical replay) ---")
    for strat in (RsiReversion(SYMBOL), MacdCrossover(SYMBOL), BollingerReversion(SYMBOL)):
        first = run_signals(strat, close)
        strat.reset()
        second = run_signals(strat, close)
        ok = first == second
        print(f"   {type(strat).__name__:<20} same signals after reset: {ok}  {'✅' if ok else '❌'}")
        results.append(ok)

    print(f"\n{'ALL PASSED ✅' if all(results) else 'SOME CHECKS FAILED ❌'}\n")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
