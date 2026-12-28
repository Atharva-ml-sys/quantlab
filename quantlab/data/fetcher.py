"""
Fetcher module — downloads OHLCV market data from external sources.

Design principle: this is the ONLY place in the codebase that knows
about yfinance. Everything downstream gets a clean, predictable DataFrame.
"""

from __future__ import annotations

import logging
import time
from datetime import date, datetime

import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)

# The exact columns every fetch returns, in this exact order.
CANONICAL_COLUMNS = ["date", "open", "high", "low", "close", "adj_close", "volume"]

# Relative tolerance for OHLC integrity. Anything at or below this is
# floating-point noise. Anything above it is a genuinely incoherent candle.
OHLC_RELATIVE_TOLERANCE = 1e-6

# If more than this fraction of candles are incoherent, the feed itself is
# suspect and we refuse the whole dataset rather than quietly dropping rows.
MAX_INCOHERENT_FRACTION = 0.01

# ...but a fraction alone is meaningless on short windows: one holiday in a
# 23-day sample is 4%. Reject only when the count is also material.
MAX_INCOHERENT_COUNT = 5


class FetchError(Exception):
    """Raised when data could not be fetched or is unusable."""


def _flatten_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    yfinance returns MultiIndex columns like ('Close', 'RELIANCE.NS')
    when auto_adjust is on. We only ever fetch one ticker at a time,
    so we drop the ticker level and keep the price level.
    """
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df


def _normalise(df: pd.DataFrame) -> pd.DataFrame:
    """
    Turn a raw yfinance frame into our canonical shape:
      - flat lowercase column names
      - 'date' as a real column (not the index)
      - an 'adj_close' column
      - sorted ascending by date, duplicates dropped
    """
    df = _flatten_columns(df.copy())

    # Index is a DatetimeIndex named 'Date' -> make it a column
    df = df.reset_index()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]

    # Forex frames sometimes use 'datetime' instead of 'date'
    if "date" not in df.columns and "datetime" in df.columns:
        df = df.rename(columns={"datetime": "date"})

    # With auto_adjust=True, 'close' is already the adjusted close.
    # We keep an explicit adj_close so the schema never changes.
    if "adj_close" not in df.columns:
        df["adj_close"] = df["close"]

    missing = [c for c in CANONICAL_COLUMNS if c not in df.columns]
    if missing:
        raise FetchError(f"Missing expected columns after normalise: {missing}")

    df = df[CANONICAL_COLUMNS]

    # Drop timezone info — we work with plain calendar dates
    df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None).dt.normalize()

    df = df.sort_values("date").drop_duplicates(subset="date", keep="last")
    return df.reset_index(drop=True)


def _incoherent_mask(df: pd.DataFrame) -> pd.Series:
    """
    True for rows where high is not the highest, or low is not the lowest,
    by more than floating-point noise.

    These occur on market holidays, where the feed synthesises a candle from
    stale quotes: open == close exactly, and high/low come from elsewhere.
    No trading happened, so the candle carries no information.
    """
    body_max = df[["open", "close", "low"]].max(axis=1)
    body_min = df[["open", "close", "high"]].min(axis=1)

    high_shortfall = (body_max - df["high"]) / df["high"]
    low_excess = (df["low"] - body_min) / df["low"]

    return (high_shortfall > OHLC_RELATIVE_TOLERANCE) | (
        low_excess > OHLC_RELATIVE_TOLERANCE
    )


def _clean(df: pd.DataFrame, ticker: str) -> pd.DataFrame:
    """
    Remove incoherent candles, loudly.

    We drop rows rather than repair them: a synthesised holiday candle has no
    true OHLC, so any "fix" would be fabrication. Prices are never modified.

    Rejection requires BOTH a high fraction AND a material count. A fraction
    alone is misleading on short windows — one New Year holiday in a one-month
    sample is 4% — while a count alone would let real corruption through on
    large ones.
    """
    bad = _incoherent_mask(df)
    n_bad = int(bad.sum())

    if n_bad == 0:
        return df

    fraction = n_bad / len(df)
    if fraction > MAX_INCOHERENT_FRACTION and n_bad > MAX_INCOHERENT_COUNT:
        raise FetchError(
            f"{n_bad}/{len(df)} candles ({fraction:.1%}) are incoherent for {ticker} "
            f"— exceeds both the {MAX_INCOHERENT_FRACTION:.0%} fraction and the "
            f"{MAX_INCOHERENT_COUNT}-candle count threshold. Feed is unreliable."
        )

    dropped_dates = df.loc[bad, "date"].dt.date.tolist()
    logger.warning(
        "Dropped %d incoherent candle(s) for %s (likely market holidays): %s",
        n_bad, ticker, dropped_dates,
    )
    return df.loc[~bad].reset_index(drop=True)


def _validate(df: pd.DataFrame, ticker: str) -> None:
    """
    Hard checks that must hold for every row that reaches the database.
    A backtest built on bad data is worse than no backtest at all.
    """
    if df.empty:
        raise FetchError(f"No rows returned for {ticker}")

    if df[["open", "high", "low", "close"]].isna().any().any():
        raise FetchError(f"NaN values in OHLC for {ticker}")

    if (df[["open", "high", "low", "close"]] <= 0).any().any():
        raise FetchError(f"Non-positive prices found for {ticker}")

    if _incoherent_mask(df).any():
        raise FetchError(f"Incoherent candles survived cleaning for {ticker}")

    # Forex has no central exchange, so no meaningful volume. That's expected.
    if (df["volume"] <= 0).all():
        logger.debug("All-zero volume for %s (expected for forex pairs)", ticker)


def fetch_ohlcv(
    ticker: str,
    start: str | date | datetime | None = None,
    end: str | date | datetime | None = None,
    interval: str = "1d",
    retries: int = 3,
    backoff: float = 2.0,
) -> pd.DataFrame:
    """
    Download adjusted OHLCV candles for a single ticker.

    Args:
        ticker:   e.g. 'RELIANCE.NS' (NSE equity) or 'EURUSD=X' (forex)
        start:    inclusive start date, e.g. '2015-01-01'. None = max history.
        end:      exclusive end date. None = today.
        interval: '1d', '1wk', '1h' ... we default to daily.
        retries:  how many times to retry on transient failure
        backoff:  seconds to wait, doubled after each failed attempt

    Returns:
        DataFrame with columns: date, open, high, low, close, adj_close, volume

    Raises:
        FetchError: if data cannot be fetched or fails validation
    """
    last_error: Exception | None = None

    for attempt in range(1, retries + 1):
        try:
            raw = yf.download(
                tickers=ticker,
                start=start,
                end=end,
                interval=interval,
                auto_adjust=True,      # split/dividend adjusted OHLC — see module docs
                progress=False,
                threads=False,
                actions=False,
            )

            if raw is None or raw.empty:
                raise FetchError(f"yfinance returned no data for {ticker}")

            df = _normalise(raw)
            df = _clean(df, ticker)
            _validate(df, ticker)

            logger.info(
                "Fetched %d candles for %s (%s to %s)",
                len(df), ticker, df["date"].min().date(), df["date"].max().date(),
            )
            return df

        except FetchError:
            # Data problems won't fix themselves on retry — fail immediately.
            raise

        except Exception as exc:  # noqa: BLE001 — transient (network, rate limit)
            last_error = exc
            if attempt < retries:
                wait = backoff * (2 ** (attempt - 1))
                logger.warning(
                    "Attempt %d/%d failed for %s (%s). Retrying in %.1fs...",
                    attempt, retries, ticker, exc, wait,
                )
                time.sleep(wait)

    raise FetchError(f"Failed to fetch {ticker} after {retries} attempts: {last_error}")

def fetch_name(ticker: str) -> str | None:
    """
    Best-effort human-readable name for a ticker (e.g. 'Pidilite Industries
    Limited'), or None if the data source doesn't have one. Never raises:
    a missing name must not block loading the prices.
    """
    try:
        info = yf.Ticker(ticker).info or {}
    except Exception as exc:  # noqa: BLE001 — metadata is optional
        logger.warning("Could not fetch name for %s: %s", ticker, exc)
        return None
    name = info.get("longName") or info.get("shortName")
    return str(name).strip() or None if name else None
