"""
Reader module — loads stored OHLCV data back out of the database.

This is the counterpart to loader.py. Everything downstream (the backtest
engine, analytics, plots) reads candles through here, so it never needs to
know whether data came from the network or the database.
"""

from __future__ import annotations

import logging

import pandas as pd
from sqlalchemy import text

from quantlab.data.db import get_engine

logger = logging.getLogger(__name__)


def list_symbols() -> pd.DataFrame:
    """Return every registered symbol with its metadata."""
    sql = text(
        "select id, ticker, name, exchange, asset_type "
        "from symbols order by ticker"
    )
    with get_engine().connect() as conn:
        return pd.read_sql(sql, conn)


def load_candles(
    ticker: str,
    start: str | None = None,
    end: str | None = None,
) -> pd.DataFrame:
    """
    Load OHLCV candles for a ticker from the database, ordered by date.

    Args:
        ticker: e.g. 'RELIANCE.NS'
        start:  optional inclusive lower bound, 'YYYY-MM-DD'
        end:    optional inclusive upper bound, 'YYYY-MM-DD'

    Returns:
        DataFrame with columns: date, open, high, low, close, adj_close, volume
        (same shape the fetcher produces). Empty DataFrame if nothing matches.
    """
    clauses = ["s.ticker = :ticker"]
    params: dict[str, object] = {"ticker": ticker}

    if start is not None:
        clauses.append("c.date >= :start")
        params["start"] = start
    if end is not None:
        clauses.append("c.date <= :end")
        params["end"] = end

    where = " and ".join(clauses)
    sql = text(
        f"""
        select c.date, c.open, c.high, c.low, c.close, c.adj_close, c.volume
        from candles c
        join symbols s on s.id = c.symbol_id
        where {where}
        order by c.date
        """
    )

    with get_engine().connect() as conn:
        df = pd.read_sql(sql, conn, params=params)

    if df.empty:
        logger.warning("No candles found in DB for %s", ticker)
        return df

    df["date"] = pd.to_datetime(df["date"])
    logger.info(
        "Loaded %d candles for %s from DB (%s to %s)",
        len(df), ticker, df["date"].min().date(), df["date"].max().date(),
    )
    return df