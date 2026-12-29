"""Checks for rate limiting and the symbols cache. Runs offline."""

import os
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from fastapi.testclient import TestClient

from quantlab.api import cache, main as api
from quantlab.api.auth import get_current_user

ORIGIN = "http://localhost:3000"


def check(label, actual, expected):
    assert actual == expected, f"{label}: expected {expected}, got {actual}"
    print(f"✅ {label}")


def main() -> None:
    client = TestClient(api.app, raise_server_exceptions=False)

    def allowed(method, path, ip, tries=70, **kwargs):
        """How many calls in a row get through before the first 429."""
        for n in range(tries):
            res = client.request(method, path, headers={"CF-Connecting-IP": ip}, **kwargs)
            if res.status_code == 429:
                return n
        return None

    reads = []

    def fake_symbols():
        reads.append(1)
        return pd.DataFrame([{"id": 1, "ticker": "TCS.NS", "name": None, "exchange": "NSE",
                              "asset_type": "equity"}])

    def no_data(*_, **__):
        raise api.HTTPException(status_code=404, detail="no data")

    body = {"symbol": "TCS.NS", "strategy": "buy_and_hold", "params": {}}
    with (patch.object(api, "list_symbols", fake_symbols),
          patch.object(api, "_load_candles_or_fetch", no_data),
          patch.object(api, "get_portfolio", lambda *_: None),
          patch.object(api, "list_portfolios", lambda user: []),
          patch.object(api, "create_portfolio", no_data),
          patch.object(api, "ensure_symbol_loaded", lambda _: 0),
          patch.dict(os.environ, {"REFRESH_SECRET": "s3cret"})):

        print("\n--- Limits ---")
        check("backtest", allowed("POST", "/api/backtest", "1.1.1.1", json=body), 10)
        check("validate has its own count",
              allowed("POST", "/api/validate", "1.1.1.1", json=body), 10)
        check("another visitor is unaffected",
              allowed("POST", "/api/backtest", "2.2.2.2", json=body), 10)
        check("symbols", allowed("GET", "/api/symbols", "1.1.1.1"), 60)
        check("strategies", allowed("GET", "/api/strategies", "1.1.1.1"), 60)
        check("health check is unlimited", allowed("GET", "/", "1.1.1.1"), None)

        check("paper still needs a login", client.get("/api/paper").status_code, 401)
        api.app.dependency_overrides[get_current_user] = lambda: "user"
        try:
            check("paper list", allowed("GET", "/api/paper", "1.1.1.1"), 30)
            check("paper create", allowed("POST", "/api/paper/create", "1.1.1.1", json=body), 30)
            check("paper get", allowed("GET", "/api/paper/a", "1.1.1.1"), 30)
            check("a different portfolio id doesn't reset it",
                  allowed("GET", "/api/paper/b", "1.1.1.1"), 0)
            check("paper step", allowed("POST", "/api/paper/a/step", "1.1.1.1"), 30)
        finally:
            api.app.dependency_overrides.clear()

        with patch.object(api, "refresh_symbol", lambda *_: 0):
            codes = {client.post("/api/admin/refresh-data",
                                 headers={"X-Refresh-Secret": "s3cret"}).status_code
                     for _ in range(70)}
        check("refresh cron is never limited", codes, {200})

        print("\n--- The 429 response ---")
        res = client.post("/api/backtest", json=body,
                          headers={"CF-Connecting-IP": "1.1.1.1", "Origin": ORIGIN})
        check("status", res.status_code, 429)
        check("message", res.json(), {"detail": "Too many requests (limit: 10 per 1 minute). "
                                                "Please wait and try again."})
        check("Retry-After", res.headers["retry-after"], "60")
        check("CORS header kept", res.headers["access-control-allow-origin"], ORIGIN)

        print("\n--- Symbols cache ---")

        def get_symbols():
            return client.get("/api/symbols", headers={"CF-Connecting-IP": "3.3.3.3"}).json()

        api._symbols_cache.clear()
        reads.clear()
        check("repeat reads match", get_symbols(), get_symbols())
        check("and hit the database once", len(reads), 1)
        with patch.object(api, "ensure_symbol_loaded", lambda _: 500):
            api._fetch_if_missing("NEW.NS")
        get_symbols()
        check("a newly fetched symbol clears it", len(reads), 2)
        now = cache.time.monotonic()
        with patch.object(cache.time, "monotonic", lambda: now + 61):
            get_symbols()
        check("it expires after the TTL", len(reads), 3)

    print("\nAll limit checks passed.")


if __name__ == "__main__":
    main()
