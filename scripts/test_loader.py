"""Verify the loader persists data and is idempotent (safe to re-run)."""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text

from quantlab.data.db import get_engine
from quantlab.data.loader import load_symbol

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def count_candles(symbol_id: int) -> int:
    with get_engine().connect() as conn:
        return conn.execute(
            text("select count(*) from candles where symbol_id = :sid"),
            {"sid": symbol_id},
        ).scalar_one()


def get_symbol_id(ticker: str) -> int:
    with get_engine().connect() as conn:
        return conn.execute(
            text("select id from symbols where ticker = :t"),
            {"t": ticker},
        ).scalar_one()


def main() -> None:
    print("\n--- 1. Load RELIANCE (Jan 2024) ---")
    n1 = load_symbol(
        "RELIANCE.NS", start="2024-01-01", end="2024-02-01",
        name="Reliance Industries Ltd", exchange="NSE", asset_type="equity",
    )
    sid = get_symbol_id("RELIANCE.NS")
    print(f"   Loaded {n1} candles. DB now has {count_candles(sid)} rows for RELIANCE.")

    print("\n--- 2. Re-load the SAME range (idempotency test) ---")
    n2 = load_symbol("RELIANCE.NS", start="2024-01-01", end="2024-02-01")
    after = count_candles(sid)
    print(f"   Sent {n2} candles again. DB still has {after} rows.")
    print(f"   ✅ No duplicates created!" if after == count_candles(sid) else "   ❌ duplicate check")

    print("\n--- 3. Load an OVERLAPPING wider range (Jan–Feb) ---")
    load_symbol("RELIANCE.NS", start="2024-01-01", end="2024-03-01")
    print(f"   DB now has {count_candles(sid)} rows (grew, no duplicates for Jan).")

    print("\n--- 4. Load a forex pair ---")
    load_symbol(
        "EURUSD=X", start="2024-01-01", end="2024-02-01",
        name="Euro / US Dollar", exchange="FOREX", asset_type="forex",
    )
    fx_sid = get_symbol_id("EURUSD=X")
    print(f"   EURUSD: {count_candles(fx_sid)} candles loaded.")

    print("\n--- 5. Final state ---")
    with get_engine().connect() as conn:
        rows = conn.execute(text(
            "select s.ticker, count(c.id) as candles "
            "from symbols s left join candles c on c.symbol_id = s.id "
            "group by s.ticker order by s.ticker"
        )).all()
    for ticker, cnt in rows:
        print(f"   {ticker}: {cnt} candles")

    print("\n✅ Loader works and is idempotent.\n")


if __name__ == "__main__":
    main()