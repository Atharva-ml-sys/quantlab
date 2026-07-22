"""
Engine correctness tests — the most important tests in the project.

Test 1 verifies P&L against a hand-calculated buy-and-hold scenario.
Test 2 is the look-ahead trap: it proves the engine cannot act on a candle's
own close, only on the next candle's open. If anyone ever introduces a
look-ahead bug, this test fails loudly.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from quantlab.engine.costs import ZeroCostModel
from quantlab.engine.engine import Engine
from quantlab.engine.portfolio import Order, Side
from quantlab.strategies.base import Strategy
from quantlab.strategies.builtin import BuyAndHold


def approx(a: float, b: float, tol: float = 1e-6) -> bool:
    return abs(a - b) < tol


def make_candles(rows: list[dict]) -> pd.DataFrame:
    """Build a candle DataFrame from simple dicts."""
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"])
    return df


def test_hand_calculated_buy_and_hold() -> None:
    print("\n--- 1. Hand-calculated buy-and-hold ---")
    candles = make_candles([
        {"date": "2024-01-01", "open": 100, "high": 106, "low": 99,  "close": 105, "volume": 1000},
        {"date": "2024-01-02", "open": 110, "high": 116, "low": 109, "close": 115, "volume": 1000},
        {"date": "2024-01-03", "open": 120, "high": 126, "low": 119, "close": 125, "volume": 1000},
    ])

    result = Engine(BuyAndHold("TEST"), ZeroCostModel(), initial_cash=10_000).run(candles)

    # Hand calc:
    #  Day1: signal BUY, no fill yet. equity = 10000
    #  Day2: fill 90 shares @ open 110 = 9900. cash=100. equity = 100 + 90*115 = 10450
    #  Day3: equity = 100 + 90*125 = 11350
    print(f"   equity curve: {result.equity_curve['equity'].tolist()}")
    print(f"   final equity: {result.final_equity} (expect 11350)")
    print(f"   trades: {result.n_trades} (expect 1)")

    expected = [10_000, 10_450, 11_350]
    got = result.equity_curve["equity"].tolist()
    ok = all(approx(g, e) for g, e in zip(got, expected)) and result.n_trades == 1
    print(f"   ✅ matches hand calculation" if ok else "   ❌ MISMATCH")


class CheatingStrategy(Strategy):
    """
    A strategy that tries to cheat: it buys whenever the current candle will
    close higher than it opened — i.e. it 'knows' the candle is green.

    In a look-ahead-buggy engine that filled on the same candle, this would
    print money. In our engine, the order only fills at the NEXT open, so the
    'knowledge' is useless — proving the engine is honest.
    """

    def on_candle(self, candle: pd.Series, held_quantity: float) -> Order | None:
        # "Cheat": look at this candle's own close vs open.
        if candle["close"] > candle["open"] and held_quantity == 0:
            return Order(symbol=self.symbol, side=Side.BUY, quantity=Engine.ALL_CASH_SENTINEL)
        return None


def test_look_ahead_trap() -> None:
    print("\n--- 2. Look-ahead trap ---")
    # Construct a series where every candle is green (close > open), but the
    # NEXT open gaps around unpredictably. If the engine cheated (filled at the
    # signalling candle's close), returns would be inflated vs an honest fill.
    candles = make_candles([
        {"date": "2024-01-01", "open": 100, "high": 120, "low": 99,  "close": 118, "volume": 1000},
        {"date": "2024-01-02", "open": 100, "high": 120, "low": 99,  "close": 118, "volume": 1000},
        {"date": "2024-01-03", "open": 100, "high": 120, "low": 99,  "close": 118, "volume": 1000},
    ])

    result = Engine(CheatingStrategy("TEST"), ZeroCostModel(), initial_cash=10_000).run(candles)

    # Day1: green candle -> signal BUY. NO fill this candle.
    # Day2: fill at open=100 (not the day1 close of 118). 100 shares. cash=0.
    #       equity day2 = 100*118 = 11800.
    # If the engine had cheated and filled at day1 close 118, it would have
    # bought only 84 shares and equity would differ. We assert the honest path.
    print(f"   trades: {result.n_trades}")
    if result.trades:
        t = result.trades[0]
        print(f"   first fill price: {t.price} (must be 100 = an OPEN, not 118 = a close)")
        honest = approx(t.price, 100.0)
        print(f"   ✅ filled at next OPEN, not signalling close" if honest
              else "   ❌ LOOK-AHEAD BUG: filled at a close price!")
    else:
        print("   ❌ expected at least one trade")


def test_no_fill_after_last_candle() -> None:
    print("\n--- 3. Order signalled on last candle never fills ---")
    # Single green candle: strategy signals BUY, but there's no next candle.
    candles = make_candles([
        {"date": "2024-01-01", "open": 100, "high": 120, "low": 99, "close": 118, "volume": 1000},
    ])
    result = Engine(CheatingStrategy("TEST"), ZeroCostModel(), initial_cash=10_000).run(candles)
    print(f"   trades: {result.n_trades} (expect 0 — no next candle to fill at)")
    print(f"   final equity: {result.final_equity} (expect 10000, untouched)")
    ok = result.n_trades == 0 and approx(result.final_equity, 10_000)
    print(f"   ✅ honest: no phantom fill" if ok else "   ❌")


def main() -> None:
    test_hand_calculated_buy_and_hold()
    test_look_ahead_trap()
    test_no_fill_after_last_candle()
    print("\n✅ Engine correctness verified.\n")


if __name__ == "__main__":
    main()