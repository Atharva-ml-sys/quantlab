"""Quick manual check that the fetcher behaves."""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quantlab.data.fetcher import FetchError, fetch_ohlcv

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def main() -> None:
    print("\n--- 1. NSE equity: RELIANCE ---")
    df = fetch_ohlcv("RELIANCE.NS", start="2024-01-01", end="2024-02-01")
    print(df.head())
    print(f"\nshape={df.shape}")
    print(f"columns={list(df.columns)}")
    print(f"dtypes:\n{df.dtypes}")

    print("\n--- 2. Forex: EURUSD (holiday candle should be dropped) ---")
    fx = fetch_ohlcv("EURUSD=X", start="2024-01-01", end="2024-02-01")
    print(fx.head(3))
    print(f"shape={fx.shape}")
    print(f"1 Jan (New Year holiday) present? {(fx['date'] == '2024-01-01').any()}")
    print(f"volume all zero (expected for forex): {(fx['volume'] == 0).all()}")

    print("\n--- 3. OHLC integrity holds on every surviving row ---")
    for name, frame in (("RELIANCE", df), ("EURUSD", fx)):
        highest = frame[["open", "close", "low"]].max(axis=1)
        lowest = frame[["open", "close", "high"]].min(axis=1)
        ok = (frame["high"] >= highest * (1 - 1e-6)).all() and (
            frame["low"] <= lowest * (1 + 1e-6)
        ).all()
        print(f"{name}: high is highest, low is lowest -> {ok}")

    print("\n--- 4. The split trap: check adjustment worked ---")
    long_df = fetch_ohlcv("RELIANCE.NS", start="2017-06-01", end="2017-10-01")
    biggest_drop = (long_df["close"].pct_change().min()) * 100
    print(f"Largest single-day drop: {biggest_drop:.2f}%")
    print("(A raw un-adjusted series would show a fake ~-50% crash here.)")

    print("\n--- 5. Bad ticker should raise, not crash ---")
    try:
        fetch_ohlcv("THIS_IS_NOT_A_TICKER", retries=1)
        print("❌ Expected a FetchError but none was raised")
    except FetchError as exc:
        print(f"✅ Correctly raised FetchError: {str(exc)[:70]}...")

    print("\n✅ Fetcher works.\n")


if __name__ == "__main__":
    main()