"""
Load a set of liquid NSE stocks (plus one forex pair) into the database.

This gives the frontend's symbol dropdown a real menu to choose from, and
roughly ten years of daily history for backtests. Idempotent — safe to re-run;
existing symbols are updated, not duplicated, and existing candles are
upserted in place.
"""

import logging
import sys
import time
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quantlab.data.loader import load_symbol

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

# (ticker, name, exchange, asset_type)
SYMBOLS = [
    # Liquid NSE large-caps — a representative menu for the dashboard.
    ("RELIANCE.NS",   "Reliance Industries Ltd",        "NSE", "equity"),
    ("TCS.NS",        "Tata Consultancy Services",      "NSE", "equity"),
    ("INFY.NS",       "Infosys Ltd",                    "NSE", "equity"),
    ("HDFCBANK.NS",   "HDFC Bank Ltd",                  "NSE", "equity"),
    ("ICICIBANK.NS",  "ICICI Bank Ltd",                 "NSE", "equity"),
    ("SBIN.NS",       "State Bank of India",            "NSE", "equity"),
    ("BHARTIARTL.NS", "Bharti Airtel Ltd",              "NSE", "equity"),
    ("ITC.NS",        "ITC Ltd",                        "NSE", "equity"),
    ("HINDUNILVR.NS", "Hindustan Unilever Ltd",         "NSE", "equity"),
    ("LT.NS",         "Larsen & Toubro Ltd",            "NSE", "equity"),
    ("AXISBANK.NS",   "Axis Bank Ltd",                  "NSE", "equity"),
    ("KOTAKBANK.NS",  "Kotak Mahindra Bank Ltd",        "NSE", "equity"),
    ("WIPRO.NS",      "Wipro Ltd",                      "NSE", "equity"),
    ("MARUTI.NS",     "Maruti Suzuki India Ltd",        "NSE", "equity"),
    ("ASIANPAINT.NS", "Asian Paints Ltd",               "NSE", "equity"),
    ("TITAN.NS",      "Titan Company Ltd",              "NSE", "equity"),
    ("SUNPHARMA.NS",  "Sun Pharmaceutical Industries",  "NSE", "equity"),
    ("BAJFINANCE.NS", "Bajaj Finance Ltd",              "NSE", "equity"),
    ("HCLTECH.NS",    "HCL Technologies Ltd",           "NSE", "equity"),
    ("TATAMOTORS.NS", "Tata Motors Ltd",                "NSE", "equity"),
    ("TATASTEEL.NS",  "Tata Steel Ltd",                 "NSE", "equity"),
    ("ULTRACEMCO.NS", "UltraTech Cement Ltd",           "NSE", "equity"),
    ("NESTLEIND.NS",  "Nestle India Ltd",               "NSE", "equity"),
    ("POWERGRID.NS",  "Power Grid Corporation of India", "NSE", "equity"),
    ("NTPC.NS",       "NTPC Ltd",                       "NSE", "equity"),
    ("ADANIENT.NS",   "Adani Enterprises Ltd",          "NSE", "equity"),
    ("JSWSTEEL.NS",   "JSW Steel Ltd",                  "NSE", "equity"),
    # Forex
    ("EURUSD=X",      "Euro / US Dollar",               "FOREX", "forex"),
]

START = "2015-01-01"
# yfinance treats `end` as exclusive, so ask for tomorrow to include today's
# candle if the market has already published it.
END = (date.today() + timedelta(days=1)).isoformat()


def main() -> None:
    print(f"\nLoading {len(SYMBOLS)} symbols ({START} to {END}, end exclusive)...\n")
    ok, failed = 0, []

    for ticker, name, exchange, asset_type in SYMBOLS:
        try:
            n = load_symbol(
                ticker, start=START, end=END,
                name=name, exchange=exchange, asset_type=asset_type,
            )
            print(f"  ✅ {ticker:<16} {n} candles")
            ok += 1
        except Exception as exc:
            print(f"  ❌ {ticker:<16} failed: {exc}")
            failed.append(ticker)
        time.sleep(1)   # be polite to the data source

    print(f"\nDone. {ok} loaded, {len(failed)} failed.")
    if failed:
        print(f"Failed: {', '.join(failed)}")
    print("Re-run the script to retry any failures (idempotent).\n")


if __name__ == "__main__":
    main()
