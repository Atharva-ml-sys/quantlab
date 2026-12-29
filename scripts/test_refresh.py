"""Checks for the daily data refresh. Runs offline: no database, no Yahoo."""

import os
import sys
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from fastapi.testclient import TestClient

from quantlab.api import main as api
from quantlab.data import loader
from quantlab.data.fetcher import FetchError

URL = "/api/admin/refresh-data"


def check(label, actual, expected):
    assert actual == expected, f"{label}: expected {expected}, got {actual}"
    print(f"✅ {label}")


def refresh(stored, fetched):
    """Run refresh_symbol on fake data; returns (added, fetch starts, rows written)."""
    engine = MagicMock()
    engine.connect().__enter__().execute().all.return_value = [
        SimpleNamespace(date=d, close=c) for d, c in stored]
    starts, written = [], []

    def fetch(_ticker, start, end):
        starts.append(str(start))
        return pd.DataFrame(fetched, columns=["date", "close"]).astype({"date": "datetime64[ns]"})

    with (patch.object(loader, "get_engine", lambda: engine),
          patch.object(loader, "fetch_ohlcv", fetch),
          patch.object(loader, "upsert_candles", lambda _id, df: written.append(len(df))),
          patch.object(loader, "ensure_symbol_loaded", lambda _: 500)):
        return loader.refresh_symbol("X.NS", 1), starts, written


def main() -> None:
    d1, d2, d3 = date(2026, 1, 5), date(2026, 1, 6), date(2026, 1, 7)
    stored = [(d2, 101.0), (d1, 100.0)]   # newest first, as the query returns

    print("\n--- One symbol ---")
    check("only new candles counted, last two refetched",
          refresh(stored, [(d1, 100.0), (d2, 101.5), (d3, 102.0)]), (1, ["2026-01-05"], [3]))
    check("up to date adds nothing",
          refresh(stored, [(d1, 100.0), (d2, 101.0)]), (0, ["2026-01-05"], [2]))
    check("a 2:1 split reloads the full history",
          refresh(stored, [(d1, 50.0), (d2, 50.5), (d3, 51.0)]),
          (1, ["2026-01-05", loader.DEFAULT_HISTORY_START], [3]))
    check("symbol without candles gets its full history", refresh([], [])[0], 500)

    print("\n--- Endpoint ---")
    client = TestClient(api.app)
    symbols = pd.DataFrame({"id": [1, 2, 3, 4], "ticker": ["NEW", "BAD", "CRASH", "SAME"]})
    calls = []

    def fake_refresh(ticker, _id):
        calls.append(ticker)
        if ticker == "BAD":
            raise FetchError("no data")
        if ticker == "CRASH":
            raise RuntimeError("password=hunter2")
        return 3 if ticker == "NEW" else 0

    with (patch.object(api, "list_symbols", lambda: symbols),
          patch.object(api, "refresh_symbol", fake_refresh)):
        with patch.dict(os.environ, {"REFRESH_SECRET": ""}):
            check("503 when no secret is configured",
                  client.post(URL, headers={"X-Refresh-Secret": ""}).status_code, 503)
        with patch.dict(os.environ, {"REFRESH_SECRET": "s3cret"}):
            check("401 without the header", client.post(URL).status_code, 401)
            check("401 with the wrong secret",
                  client.post(URL, headers={"X-Refresh-Secret": "nope"}).status_code, 401)
            check("nothing ran while unauthorised", calls, [])
            res = client.post(URL, headers={"X-Refresh-Secret": "s3cret"})
    check("200 with the right secret", res.status_code, 200)
    check("failures don't stop the rest", calls, ["NEW", "BAD", "CRASH", "SAME"])
    check("summary", res.json(), {
        "symbols_updated": 1, "candles_added": 3, "skipped": 1,
        "errors": [{"symbol": "BAD", "error": "no data"},
                   {"symbol": "CRASH", "error": "RuntimeError (see server logs)"}]})
    print("\nAll refresh checks passed.")


if __name__ == "__main__":
    main()
