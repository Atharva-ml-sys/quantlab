"""
Performance metrics — turning an equity curve into a report card.

Every metric here derives from one input: the equity curve produced by a
backtest. Return alone is not a verdict; these numbers put that return in the
context of the risk taken to earn it.

Annualisation uses 252 trading days. Returns scale linearly with time,
volatility scales with its square root (variance is linear, vol is its root) —
hence the sqrt(252) factor.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

TRADING_DAYS_PER_YEAR = 252
DEFAULT_RISK_FREE_RATE = 0.065  # ~6.5%, typical Indian govt bond / FD yield

# Below this, a standard deviation is numerically indistinguishable from zero.
# Comparing floats to exact 0 lets values like 1e-17 through, and dividing by
# them blows a ratio up to meaningless magnitudes. A strategy that sits in cash
# for long stretches produces exactly this situation.
MIN_STD = 1e-10


@dataclass
class PerformanceMetrics:
    """The standard report card for one backtest run."""

    total_return_pct: float
    cagr_pct: float
    volatility_pct: float
    sharpe: float
    sortino: float
    max_drawdown_pct: float
    max_drawdown_duration_days: int
    best_day_pct: float
    worst_day_pct: float
    n_days: int

    def summary(self) -> str:
        return "\n".join([
            f"  Total return       : {self.total_return_pct:+.2f}%",
            f"  CAGR               : {self.cagr_pct:+.2f}%",
            f"  Volatility (ann.)  : {self.volatility_pct:.2f}%",
            f"  Sharpe ratio       : {self.sharpe:.2f}",
            f"  Sortino ratio      : {self.sortino:.2f}",
            f"  Max drawdown       : {self.max_drawdown_pct:.2f}%",
            f"  Longest drawdown   : {self.max_drawdown_duration_days} days",
            f"  Best day           : {self.best_day_pct:+.2f}%",
            f"  Worst day          : {self.worst_day_pct:+.2f}%",
            f"  Trading days       : {self.n_days}",
        ])


def daily_returns(equity: pd.Series) -> pd.Series:
    """Percentage change from one day to the next, first day dropped."""
    return equity.pct_change().dropna()


def cagr(equity: pd.Series, dates: pd.Series) -> float:
    """
    Compound annual growth rate: the constant yearly rate that would take you
    from the first value to the last over the actual elapsed time.

    Uses calendar time (not trading days) because a year is a year.
    """
    if len(equity) < 2:
        return 0.0

    start_value, end_value = float(equity.iloc[0]), float(equity.iloc[-1])
    if start_value <= 0:
        return 0.0

    days = (pd.to_datetime(dates.iloc[-1]) - pd.to_datetime(dates.iloc[0])).days
    years = days / 365.25
    if years <= 0:
        return 0.0

    return ((end_value / start_value) ** (1 / years) - 1) * 100


def annualised_volatility(returns: pd.Series) -> float:
    """Standard deviation of daily returns, scaled to a year by sqrt(252)."""
    if len(returns) < 2:
        return 0.0
    return float(returns.std(ddof=1) * np.sqrt(TRADING_DAYS_PER_YEAR) * 100)


def sharpe_ratio(
    returns: pd.Series, risk_free_rate: float = DEFAULT_RISK_FREE_RATE
) -> float:
    """
    Return earned per unit of total volatility, above the risk-free rate.

    A strategy that earns 20% with wild swings can score worse than one earning
    15% smoothly — which is the entire point of the measure.

    When volatility is numerically zero the ratio is undefined, not infinite,
    so we return 0.0 rather than a spuriously enormous number.
    """
    if len(returns) < 2:
        return 0.0

    daily_rf = risk_free_rate / TRADING_DAYS_PER_YEAR
    excess = returns - daily_rf
    std = excess.std(ddof=1)
    if std < MIN_STD:
        return 0.0
    return float(excess.mean() / std * np.sqrt(TRADING_DAYS_PER_YEAR))


def sortino_ratio(
    returns: pd.Series, risk_free_rate: float = DEFAULT_RISK_FREE_RATE
) -> float:
    """
    Like Sharpe, but only downside deviation is counted as risk.

    Sharpe punishes upside volatility, which no investor actually minds.
    Sortino measures the volatility that hurts.

    Same guard as Sharpe: if downside deviation is numerically zero the ratio
    is undefined, so we report 0.0.
    """
    if len(returns) < 2:
        return 0.0

    daily_rf = risk_free_rate / TRADING_DAYS_PER_YEAR
    excess = returns - daily_rf
    downside = excess[excess < 0]
    if len(downside) < 2:
        return 0.0

    downside_std = downside.std(ddof=1)
    if downside_std < MIN_STD:
        return 0.0
    return float(excess.mean() / downside_std * np.sqrt(TRADING_DAYS_PER_YEAR))


def drawdown_series(equity: pd.Series) -> pd.Series:
    """
    Percentage below the running peak, at every point in time.

    Zero means we're at a new high; -15 means the account is 15% below its
    best-ever value.
    """
    running_peak = equity.cummax()
    return (equity - running_peak) / running_peak * 100


def max_drawdown(equity: pd.Series) -> float:
    """The deepest peak-to-trough fall, as a negative percentage."""
    if equity.empty:
        return 0.0
    return float(drawdown_series(equity).min())


def max_drawdown_duration(equity: pd.Series) -> int:
    """
    Longest stretch (in rows) spent below a previous peak.

    Depth is only half the story — a 20% drawdown that recovers in a month is
    very different from one that takes three years.
    """
    if equity.empty:
        return 0

    dd = drawdown_series(equity)
    longest = current = 0
    for value in dd:
        if value < 0:
            current += 1
            longest = max(longest, current)
        else:
            current = 0
    return longest


def compute_metrics(
    equity_curve: pd.DataFrame,
    risk_free_rate: float = DEFAULT_RISK_FREE_RATE,
) -> PerformanceMetrics:
    """
    Build the full report card from a backtest's equity curve.

    Args:
        equity_curve: DataFrame with 'date' and 'equity' columns
        risk_free_rate: annual rate used as the Sharpe/Sortino baseline
    """
    if equity_curve.empty:
        raise ValueError("Cannot compute metrics on an empty equity curve")

    equity = equity_curve["equity"].astype(float)
    dates = equity_curve["date"]
    rets = daily_returns(equity)

    start_value, end_value = float(equity.iloc[0]), float(equity.iloc[-1])
    total_return = (end_value - start_value) / start_value * 100

    return PerformanceMetrics(
        total_return_pct=total_return,
        cagr_pct=cagr(equity, dates),
        volatility_pct=annualised_volatility(rets),
        sharpe=sharpe_ratio(rets, risk_free_rate),
        sortino=sortino_ratio(rets, risk_free_rate),
        max_drawdown_pct=max_drawdown(equity),
        max_drawdown_duration_days=max_drawdown_duration(equity),
        best_day_pct=float(rets.max() * 100) if len(rets) else 0.0,
        worst_day_pct=float(rets.min() * 100) if len(rets) else 0.0,
        n_days=len(equity),
    )