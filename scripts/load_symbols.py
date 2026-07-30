"""
Load a set of liquid NSE stocks into the database for the dashboard.

This gives the frontend's symbol dropdown a real menu to choose from, so the
platform demonstrates on more than one instrument. Idempotent — safe to re-run;
existing symbols are updated, not duplicated.
"""

import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quantlab.data.loader import load_symbol

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

# Liquid NSE large-caps — a representative menu for the dashboard.
SYMBOLS = [
    ("TCS.NS",        "Tata Consultancy Services"),
    ("INFY.NS",       "Infosys Ltd"),
    ("HDFCBANK.NS",   "HDFC Bank Ltd"),
    ("ICICIBANK.NS",  "ICICI Bank Ltd"),
    ("SBIN.NS",       "State Bank of India"),
    ("BHARTIARTL.NS", "Bharti Airtel Ltd"),
    ("ITC.NS",        "ITC Ltd"),
    ("HINDUNILVR.NS", "Hindustan Unilever Ltd"),
    ("LT.NS",         "Larsen & Toubro Ltd"),
    ("AXISBANK.NS",   "Axis Bank Ltd"),
    ("KOTAKBANK.NS",  "Kotak Mahindra Bank Ltd"),
    ("WIPRO.NS",      "Wipro Ltd"),
]

START = "2023-01-01"
END = "2024-12-31"


def main() -> None:
    print(f"\nLoading {len(SYMBOLS)} symbols ({START} to {END})...\n")
    ok, failed = 0, []

    for ticker, name in SYMBOLS:
        try:
            n = load_symbol(
                ticker, start=START, end=END,
                name=name, exchange="NSE", asset_type="equity",
            )
            print(f"  ✅ {ticker:<16} {n} candles")
            ok += 1
            time.sleep(1)   # be polite to the data source
        except Exception as exc:
            print(f"  ❌ {ticker:<16} failed: {exc}")
            failed.append(ticker)

    print(f"\nDone. {ok} loaded, {len(failed)} failed.")
    if failed:
        print(f"Failed: {', '.join(failed)}")
    print("Re-run the script to retry any failures (idempotent).\n")


if __name__ == "__main__":
    main()