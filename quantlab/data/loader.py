"""
Loader module — persists fetched OHLCV data into the database.

The load is idempotent: running it repeatedly for overlapping date ranges
produces no duplicates, thanks to the unique (symbol_id, date) constraint
and an ON CONFLICT upsert. You can safely re-run a load to top up data.
"""

from __future__ import annotations

import logging
from datetime import date, timedelta

import pandas as pd
from sqlalchemy import column, table, text
from sqlalchemy.dialects.postgresql import insert as pg_insert

from quantlab.data.db import get_engine
from quantlab.data.fetcher import fetch_name, fetch_ohlcv

logger = logging.getLogger(__name__)

# Lightweight handle on the candles table for the batched upsert below.
_CANDLE_COLUMNS = ("symbol_id", "date", "open", "high", "low", "close", "adj_close", "volume")
_candles = table("candles", *(column(c) for c in _CANDLE_COLUMNS))

# Rows per INSERT statement. One round trip per batch instead of per row: on a
# remote database that's the difference between ~40s and ~1s for 12 years.
_UPSERT_BATCH_SIZE = 1000

# Default history for bulk loads and on-demand fetches of new symbols.
DEFAULT_HISTORY_START = "2015-01-01"

# A stored close differing from the source's by more than this (relative) means
# a split or dividend has re-adjusted the history, not just rounding.
READJUSTMENT_TOLERANCE = 5e-4


def default_history_end() -> str:
    """Tomorrow's date: yfinance treats `end` as exclusive, so this includes today."""
    return (date.today() + timedelta(days=1)).isoformat()


def upsert_symbol(
    ticker: str,
    name: str | None = None,
    exchange: str | None = None,
    asset_type: str = "equity",
) -> int:
    """
    Register a symbol (or update its metadata) and return its database id.

    Uses ON CONFLICT on the unique `ticker` so calling it twice for the same
    ticker updates rather than duplicates. The RETURNING clause hands back the
    id whether the row was freshly inserted or already existed.
    """
    engine = get_engine()
    sql = text(
        """
        insert into symbols (ticker, name, exchange, asset_type)
        values (:ticker, :name, :exchange, :asset_type)
        on conflict (ticker) do update
            set name       = coalesce(excluded.name, symbols.name),
                exchange   = coalesce(excluded.exchange, symbols.exchange),
                asset_type = excluded.asset_type
        returning id
        """
    )
    with engine.begin() as conn:
        symbol_id = conn.execute(
            sql,
            {
                "ticker": ticker,
                "name": name,
                "exchange": exchange,
                "asset_type": asset_type,
            },
        ).scalar_one()

    logger.info("Registered symbol %s -> id=%d", ticker, symbol_id)
    return symbol_id


def upsert_candles(symbol_id: int, df: pd.DataFrame) -> int:
    """
    Insert or update candle rows for a symbol. Returns the number of rows sent.

    The unique (symbol_id, date) constraint makes this safe to re-run: existing
    dates are updated in place, new dates are inserted. Prices are never
    duplicated no matter how many times the same range is loaded.
    """
    if df.empty:
        logger.warning("No candles to load for symbol_id=%d", symbol_id)
        return 0

    records = [
        {
            "symbol_id": symbol_id,
            "date": row.date.date(),
            "open": float(row.open),
            "high": float(row.high),
            "low": float(row.low),
            "close": float(row.close),
            "adj_close": float(row.adj_close),
            "volume": int(row.volume),
        }
        for row in df.itertuples(index=False)
    ]

    # Multi-row INSERT ... ON CONFLICT (symbol_id, date) DO UPDATE, in batches.
    # Same semantics as a per-row upsert, a fraction of the round trips.
    with get_engine().begin() as conn:
        for i in range(0, len(records), _UPSERT_BATCH_SIZE):
            stmt = pg_insert(_candles).values(records[i:i + _UPSERT_BATCH_SIZE])
            stmt = stmt.on_conflict_do_update(
                index_elements=["symbol_id", "date"],
                set_={c: stmt.excluded[c] for c in _CANDLE_COLUMNS[2:]},
            )
            conn.execute(stmt)

    logger.info("Upserted %d candles for symbol_id=%d", len(records), symbol_id)
    return len(records)


def load_symbol(
    ticker: str,
    start: str | None = None,
    end: str | None = None,
    name: str | None = None,
    exchange: str | None = None,
    asset_type: str = "equity",
) -> int:
    """
    Fetch a symbol's OHLCV data and persist it end to end.

    This is the one function callers use: it fetches, registers the symbol,
    and upserts the candles. Returns the number of candles loaded.
    """
    df = fetch_ohlcv(ticker, start=start, end=end)
    symbol_id = upsert_symbol(ticker, name=name, exchange=exchange, asset_type=asset_type)
    n = upsert_candles(symbol_id, df)
    logger.info("Loaded %s: %d candles into the database", ticker, n)
    return n

def has_candles(ticker: str) -> bool:
    """True if the ticker is registered and has at least one stored candle."""
    sql = text(
        """
        select exists (
            select 1 from candles c
            join symbols s on s.id = c.symbol_id
            where s.ticker = :ticker
        )
        """
    )
    with get_engine().connect() as conn:
        return bool(conn.execute(sql, {"ticker": ticker}).scalar_one())


def infer_market(ticker: str) -> tuple[str | None, str]:
    """Best-guess (exchange, asset_type) from a Yahoo ticker's suffix."""
    if ticker.endswith(".NS"):
        return "NSE", "equity"
    if ticker.endswith(".BO"):
        return "BSE", "equity"
    if ticker.endswith("=X"):
        return "FOREX", "forex"
    return None, "equity"


def ensure_symbol_loaded(ticker: str) -> int:
    """
    Make sure a ticker has history in the database, fetching it if not.

    If any candles are already stored this does nothing and returns 0 — it
    never re-fetches or tops up existing symbols. Otherwise it loads the full
    default history (DEFAULT_HISTORY_START to today) through load_symbol and
    returns the number of candles stored.

    Raises:
        FetchError: if the data source has nothing for the ticker (invalid or
            delisted) or the data fails quality checks. Nothing is written in
            that case: load_symbol fetches before it registers the symbol.
    """
    if has_candles(ticker):
        return 0
    exchange, asset_type = infer_market(ticker)
    logger.info("%s not in database; fetching full history on demand", ticker)
    n = load_symbol(
        ticker,
        start=DEFAULT_HISTORY_START,
        end=default_history_end(),
        exchange=exchange,
        asset_type=asset_type,
    )
    # Fill in the company name once the data is safely stored (best effort).
    name = fetch_name(ticker)
    if name:
        upsert_symbol(ticker, name=name, exchange=exchange, asset_type=asset_type)
    return n


def refresh_symbol(ticker: str, symbol_id: int) -> int:
    """
    Top up a registered symbol with candles newer than the last stored one.

    Returns the number of new candles (0 if already up to date). The last two
    stored candles are fetched again as well:
      - the last may have been stored mid-session, so it gets its final values;
      - the one before should not have changed. If it has, a split or dividend
        re-adjusted the source's past prices, and appending to the old ones
        would leave a false jump, so the full history is reloaded instead.

    Raises:
        FetchError: if the source has no data or it fails quality checks.
            Nothing is written in that case.
    """
    sql = text(
        "select date, close from candles where symbol_id = :id "
        "order by date desc limit 2"
    )
    with get_engine().connect() as conn:
        stored = conn.execute(sql, {"id": symbol_id}).all()
    if not stored:
        return ensure_symbol_loaded(ticker)

    last, previous = stored[0], stored[-1]
    df = fetch_ohlcv(ticker, start=previous.date, end=default_history_end())

    if previous.date != last.date:
        refetched = df.loc[df["date"] == pd.Timestamp(previous.date), "close"]
        old_close = float(previous.close)
        if (abs(refetched - old_close) > READJUSTMENT_TOLERANCE * old_close).any():
            logger.info("%s prices were re-adjusted; reloading full history", ticker)
            df = fetch_ohlcv(ticker, start=DEFAULT_HISTORY_START, end=default_history_end())

    upsert_candles(symbol_id, df)
    return int((df["date"] > pd.Timestamp(last.date)).sum())
