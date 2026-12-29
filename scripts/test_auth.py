"""
Checks for login and portfolio ownership. Runs offline: signs its own tokens
and swaps in an in-memory database, so nothing touches Supabase.
"""

import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Set before importing quantlab: load_dotenv doesn't override existing values.
os.environ["SUPABASE_URL"] = "https://test.supabase.co"
os.environ["SUPABASE_JWT_SECRET"] = SECRET = "test-secret-that-is-long-enough-for-hs256"

import jwt
import pandas as pd
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient

from quantlab.api import auth, main as api
from quantlab.engine.portfolio import Side
from quantlab.paper import engine, store

ALICE, BOB = str(uuid4()), str(uuid4())
KEY = ec.generate_private_key(ec.SECP256R1())
OTHER_KEY = ec.generate_private_key(ec.SECP256R1())


class FakeQuery:
    """The few Supabase query-builder calls that store.py uses."""

    def __init__(self, rows):
        self.rows, self.filters, self.action, self.values = rows, [], "select", None

    def select(self, *_):
        return self

    def order(self, *_, **__):
        return self

    def insert(self, values):
        self.action, self.values = "insert", values
        return self

    def update(self, values):
        self.action, self.values = "update", values
        return self

    def eq(self, column, value):
        self.filters.append((column, value))
        return self

    def execute(self):
        if self.action == "insert":
            row = {"id": str(uuid4()), "created_at": "t", "updated_at": "t",
                   "date": "t", **self.values}
            self.rows.append(row)
            return SimpleNamespace(data=[row])
        found = [r for r in self.rows if all(r[c] == v for c, v in self.filters)]
        if self.action == "update":
            for row in found:
                row.update(self.values)
        return SimpleNamespace(data=[dict(r) for r in found])


class FakeSupabase:
    def __init__(self):
        self.tables = {"paper_portfolios": [], "paper_trades": []}

    def table(self, name):
        return FakeQuery(self.tables[name])


class ScriptedStrategy:
    """Always wants to be in the market, or always out of it."""

    def __init__(self, side):
        self.side = side

    def reset(self):
        pass

    def on_candle(self, *_):
        return SimpleNamespace(side=self.side)


def token(user=ALICE, key=KEY, alg="ES256", drop=(), **overrides):
    claims = {"sub": user, "aud": "authenticated", "exp": time.time() + 600,
              "iss": "https://test.supabase.co/auth/v1", **overrides}
    return jwt.encode({k: v for k, v in claims.items() if k not in drop}, key, algorithm=alg)


def bearer(value):
    return {"Authorization": f"Bearer {value}"}


def check(label, actual, expected):
    assert actual == expected, f"{label}: expected {expected}, got {actual}"
    print(f"✅ {label}")


def main() -> None:
    db = FakeSupabase()
    jwks = SimpleNamespace(
        get_signing_key_from_jwt=lambda _: SimpleNamespace(key=KEY.public_key()))
    client = TestClient(api.app)

    with (patch.object(store, "get_supabase", lambda: db),
          patch.object(auth, "_jwks_client", lambda: jwks),
          patch.object(api, "_fetch_if_missing", lambda _: 0),
          patch.object(engine, "_latest_price", lambda _: 100.0),
          patch.object(engine, "load_candles", lambda _: pd.DataFrame())):

        def status(value):
            return client.get("/api/paper", headers=bearer(value)).status_code

        print("\n--- Tokens ---")
        check("ES256 token accepted", status(token()), 200)
        check("HS256 token accepted", status(token(key=SECRET, alg="HS256")), 200)
        check("garbage rejected", status("nonsense"), 401)
        check("wrong ES256 key rejected", status(token(key=OTHER_KEY)), 401)
        check("wrong HS256 secret rejected", status(token(key="x" * 40, alg="HS256")), 401)
        check("unsigned token rejected", status(token(key=None, alg="none")), 401)
        check("expired token rejected", status(token(exp=time.time() - 60)), 401)
        check("wrong audience rejected", status(token(aud="anon")), 401)
        check("wrong issuer rejected", status(token(iss="https://evil.example")), 401)
        check("missing user id rejected", status(token(drop=("sub",))), 401)
        with patch.dict(os.environ, {"SUPABASE_JWT_SECRET": ""}):
            check("HS256 rejected when no secret is set",
                  status(token(key=SECRET, alg="HS256")), 401)

        def keys_down(_):
            raise jwt.PyJWKClientConnectionError("down")
        with patch.object(jwks, "get_signing_key_from_jwt", keys_down):
            check("signing keys unreachable is a 503", status(token()), 503)

        print("\n--- Endpoint access without a login ---")
        for method, path in [("POST", "/api/paper/create"), ("GET", "/api/paper"),
                             ("GET", "/api/paper/x"), ("POST", "/api/paper/x/step")]:
            check(f"{method} {path} needs login",
                  client.request(method, path, json={"symbol": "TCS.NS"}).status_code, 401)
        check("/ is public", client.get("/").status_code, 200)
        check("/api/strategies is public", client.get("/api/strategies").status_code, 200)
        with patch.object(api, "list_symbols", lambda: pd.DataFrame()):
            check("/api/symbols is public", client.get("/api/symbols").status_code, 200)
        # An empty body fails validation (422), which shows no login was asked for.
        for path in ("/api/backtest", "/api/validate"):
            check(f"{path} is public", client.post(path, json={}).status_code, 422)

        print("\n--- Ownership ---")
        alice, bob = bearer(token(ALICE)), bearer(token(BOB))
        created = client.post("/api/paper/create", json={"symbol": "TCS.NS"}, headers=alice)
        check("create works", created.status_code, 200)
        pid = created.json()["id"]
        check("owner is stored", db.tables["paper_portfolios"][0]["user_id"], ALICE)
        check("owner sees it listed", len(client.get("/api/paper", headers=alice).json()), 1)
        check("others don't", client.get("/api/paper", headers=bob).json(), [])
        check("owner can open it", client.get(f"/api/paper/{pid}", headers=alice).status_code, 200)
        check("others get a 404", client.get(f"/api/paper/{pid}", headers=bob).status_code, 404)
        check("others can't step it",
              client.post(f"/api/paper/{pid}/step", headers=bob).status_code, 404)

        print("\n--- Trade quantities ---")
        for side in (Side.BUY, Side.SELL):
            with patch.object(api, "build_strategy", lambda *_: ScriptedStrategy(side)):
                step = client.post(f"/api/paper/{pid}/step", headers=alice)
                check(f"{side.name} step works", step.status_code, 200)
        buy, sell = db.tables["paper_trades"]
        check("sides recorded", (buy["side"], sell["side"]), ("buy", "sell"))
        assert buy["quantity"] > 0
        check("sell records the quantity sold", sell["quantity"], buy["quantity"])

    print("\nAll auth checks passed.")


if __name__ == "__main__":
    main()
