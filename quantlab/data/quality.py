"""
Data quality module — reports gaps and basic health of stored candle data.

This does not delete or repair anything. It surfaces information — how many
candles, over what range, and where trading days appear to be missing — so
you know what you're backtesting on. An honest platform tells you where the
holes are rather than silently papering over them.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class QualityReport:
    """A plain summary of one symbol's stored candle data."""

    ticker: str
    n_candles: int
    start_date: pd.Timestamp | None
    end_date: pd.Timestamp | None
    missing_business_days: list[pd.Timestamp]

    def summary(self) -> str:
        if self.n_candles == 0:
            return f"{self.ticker}: no data."

        lines = [
            f"Quality report for {self.ticker}",
            f"  candles:     {self.n_candles}",
            f"  date range:  {self.start_date.date()} to {self.end_date.date()}",
            f"  missing business days: {len(self.missing_business_days)}",
        ]
        if self.missing_business_days:
            preview = ", ".join(
                d.date().isoformat() for d in self.missing_business_days[:8]
            )
            more = "" if len(self.missing_business_days) <= 8 else " ..."
            lines.append(f"    e.g. {preview}{more}")
        return "\n".join(lines)


def check_quality(ticker: str, df: pd.DataFrame) -> QualityReport:
    """
    Build a quality report from a candle DataFrame (as returned by the reader).

    "Missing business days" = weekdays between the first and last candle that
    have no row. Note: this WILL include public holidays (NSE/forex holidays
    are weekdays with no trading), so a non-zero count is normal and expected.
    The point is visibility, not alarm.
    """
    if df.empty:
        return QualityReport(ticker, 0, None, None, [])

    dates = pd.to_datetime(df["date"]).dt.normalize()
    start, end = dates.min(), dates.max()

    # All weekdays in the range (Mon–Fri)
    all_business_days = pd.bdate_range(start=start, end=end)
    present = set(dates)
    missing = [d for d in all_business_days if d not in present]

    return QualityReport(
        ticker=ticker,
        n_candles=len(df),
        start_date=start,
        end_date=end,
        missing_business_days=missing,
    )