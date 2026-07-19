"""
Loader module — persists fetched OHLCV data into the database.

The load is idempotent: running it repeatedly for overlapping date ranges
produces no duplicates, thanks to the unique (symbol_id, date) constraint
and an ON CONFLICT upsert. You can safely re-run a load to top up data.
"""

from __future__ import annotations

import logging

import pandas as pd
from sqlalchemy import text

from quantlab.data.db import get_engine
from quantlab.data.fetcher import fetch_ohlcv

logger = logging.getLogger(__name__)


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

    engine = get_engine()
    sql = text(
        """
        insert into candles
            (symbol_id, date, open, high, low, close, adj_close, volume)
        values
            (:symbol_id, :date, :open, :high, :low, :close, :adj_close, :volume)
        on conflict (symbol_id, date) do update
            set open      = excluded.open,
                high      = excluded.high,
                low       = excluded.low,
                close     = excluded.close,
                adj_close = excluded.adj_close,
                volume    = excluded.volume
        """
    )
    with engine.begin() as conn:
        conn.execute(sql, records)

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