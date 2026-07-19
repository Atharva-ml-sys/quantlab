"""
Database module — the single place that knows how to talk to Supabase.

Two clients are exposed:
  - `get_supabase()`  : Supabase client (RLS-bypassing service role) for
                        table reads/writes via the REST API.
  - `get_engine()`    : SQLAlchemy engine over the Postgres connection string,
                        for bulk inserts and raw SQL where that's faster.

Both read their credentials from environment variables loaded from `.env`.
Nothing else in the codebase should read these secrets directly.
"""

from __future__ import annotations

import os
from functools import lru_cache

from dotenv import load_dotenv

# Load .env once, when this module is first imported.
load_dotenv()


def _require(name: str) -> str:
    """Fetch an env var or fail loudly — a missing secret is a setup bug."""
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"Environment variable {name} is not set. "
            f"Check your .env file in the project root."
        )
    return value


@lru_cache(maxsize=1)
def get_supabase():
    """
    Return a cached Supabase client authenticated with the service role key.

    The service role bypasses Row Level Security, which is correct for a
    trusted backend process that owns the data. This client must never be
    shipped to a browser.
    """
    from supabase import create_client

    url = _require("SUPABASE_URL")
    key = _require("SUPABASE_SERVICE_KEY")
    return create_client(url, key)


@lru_cache(maxsize=1)
def get_engine():
    """
    Return a cached SQLAlchemy engine over the Postgres connection string.

    Used for bulk operations (loading thousands of candle rows) where going
    through the REST API would be slow. `pool_pre_ping` quietly checks a
    connection is alive before handing it out, so a dropped pooled connection
    doesn't surface as a random error mid-run.
    """
    from sqlalchemy import create_engine

    return create_engine(
        _require("DATABASE_URL"),
        pool_pre_ping=True,
    )