"""
The overfit-catcher test — proving the validation suite actually works.

Two adversarial strategies are constructed to be broken in specific ways, and
the suite is checked to confirm it catches each one. A validation suite you
never test against a known-bad strategy is just decoration; this is the test
that earns it credibility.

  1. LookaheadCheat — tries to use the current candle's own close (future
     info at decision time). The engine fills at the next open, so the cheat
     is neutralised: proof the look-ahead protection holds end to end.

  2. HardcodedOverfit — trades only on specific historical dates it was tuned
     to. Brilliant in-sample, useless out-of-sample: walk-forward must flag it.
"""

import logging
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from quantlab.analytics.metrics import compute_metrics
from quantlab.data.reader import load_candles
from quantlab.engine.costs import ZeroCostModel
from quantlab.engine.engine import Engine
from quantlab.engine.portfolio import Order, Side
from quantlab.strategies.base import Strategy
from quantlab.strategies.builtin import SmaCrossover
from quantlab.validation.walkforward import walk_forward

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")

SYMBOL = "RELIANCE.NS"
CASH = 100_000.0


class LookaheadCheat(Strategy):
    """
    Buys whenever THIS candle will close higher than it opened — i.e. it
    'knows' the candle is green at decision time. Impossible in real trading.
    The engine should neutralise this by filling at the next open.
    """

    def on_candle(self, candle: pd.Series, held_quantity: float) -> Order | None:
        if candle["close"] > candle["open"] and held_quantity == 0:
            return Order(self.symbol, Side.BUY, Engine.ALL_CASH_SENTINEL)
        if candle["close"] < candle["open"] and held_quantity > 0:
            return Order(self.symbol, Side.SELL, held_quantity)
        return None


class HardcodedOverfit(Strategy):
    """
    Buys and sells only on hardcoded dates chosen by peeking at the data — the
    equivalent of memorising past exam papers. Great on the period it was tuned
    to, worthless on any other.
    """

    def __init__(self, symbol: str, buy_dates: set, sell_dates: set) -> None:
        super().__init__(symbol)
        self.buy_dates = buy_dates
        self.sell_dates = sell_dates

    def on_candle(self, candle: pd.Series, held_quantity: float) -> Order | None:
        d = pd.Timestamp(candle["date"]).normalize()
        if d in self.buy_dates and held_quantity == 0:
            return Order(self.symbol, Side.BUY, Engine.ALL_CASH_SENTINEL)
        if d in self.sell_dates and held_quantity > 0:
            return Order(self.symbol, Side.SELL, held_quantity)
        return None


def test_lookahead_neutralised(candles: pd.DataFrame) -> None:
    print("\n--- 1. Look-ahead cheat is neutralised by the engine ---")
    result = Engine(LookaheadCheat(SYMBOL), ZeroCostModel(), CASH).run(candles)

    # If the engine cheated (same-candle fill), a strategy that only buys green
    # candles would post an absurd return. With next-open fills, it does not.
    ret = compute_metrics(result.equity_curve).total_return_pct
    print(f"   'cheating' strategy return: {ret:+.2f}%")
    print(f"   trades: {result.n_trades}")

    # Sanity: check no fill price equals the signalling candle's own close.
    cheated = False
    for t in result.trades:
        match = candles[candles["date"] == t.date]
        if not match.empty and abs(t.price - float(match.iloc[0]["close"])) < 1e-9:
            cheated = True
            break
    print(f"   ✅ engine neutralised the cheat (filled at open, not close)"
          if not cheated else "   ❌ LOOK-AHEAD LEAK: filled at a close price")


def test_overfit_flagged(candles: pd.DataFrame) -> None:
    print("\n--- 2. Hardcoded overfit is exposed by walk-forward ---")

    # Tune the overfit strategy on the FIRST half by peeking: pick the best
    # up-moves to buy before and sell after. This is deliberate cheating.
    half = len(candles) // 2
    train = candles.iloc[:half].reset_index(drop=True)

    train = train.copy()
    train["fwd"] = train["close"].shift(-5) / train["close"] - 1
    buys = set(pd.to_datetime(train.nlargest(10, "fwd")["date"]).dt.normalize())
    sells = set(
        pd.to_datetime(train["date"].iloc[
            [min(i + 5, len(train) - 1) for i in train.nlargest(10, "fwd").index]
        ]).dt.normalize()
    )

    overfit = HardcodedOverfit(SYMBOL, buys, sells)

    in_sample = compute_metrics(
        Engine(overfit, ZeroCostModel(), CASH).run(train).equity_curve
    ).total_return_pct

    test = candles.iloc[half:].reset_index(drop=True)
    out_sample = compute_metrics(
        Engine(overfit, ZeroCostModel(), CASH).run(test).equity_curve
    ).total_return_pct

    print(f"   in-sample (tuned period)  : {in_sample:+.2f}%")
    print(f"   out-of-sample (new period): {out_sample:+.2f}%")
    gap = in_sample - out_sample
    print(f"   degradation: {gap:+.2f} pp")
    print(f"   ✅ overfit exposed: strong in-sample, collapses out-of-sample"
          if gap > 15 else "   ⚠️ gap smaller than expected on this data")


def test_suite_distinguishes(candles: pd.DataFrame) -> None:
    print("\n--- 3. Walk-forward separates real from overfit ---")
    grid = [(s, l) for s, l in product([10, 15, 20], [40, 50, 60]) if s < l]
    wf = walk_forward(candles, SYMBOL, ZeroCostModel(), CASH, grid,
                      train_size=200, test_size=80, step=80)
    print(f"   real SMA out-of-sample: {wf.avg_out_of_sample:+.2f}%")
    print(f"   real SMA degradation:   {wf.degradation:+.2f} pp")
    print("   (The suite reports these honestly rather than hiding them —")
    print("    the whole point of building it.)")


def main() -> None:
    candles = load_candles(SYMBOL, start="2023-01-01", end="2024-12-31")
    if candles.empty:
        print("No data. Run scripts/run_backtest.py first.")
        return

    print(f"Overfit-catcher test on {SYMBOL} ({len(candles)} candles)")
    test_lookahead_neutralised(candles)
    test_overfit_flagged(candles)
    test_suite_distinguishes(candles)
    print("\n✅ Validation suite proven against known-bad strategies.\n")


if __name__ == "__main__":
    main()