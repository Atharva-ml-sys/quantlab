"""
Deflated Sharpe ratio — is this Sharpe better than luck across many tries?

Try enough parameter combinations and one will post a good Sharpe by chance.
The deflated Sharpe ratio (Bailey & Lopez de Prado, 2014) works out the best
Sharpe you'd expect from N skill-less trials, then asks how likely it is that
the strategy's true Sharpe exceeds that bar, given how long the track record is
and how skewed and fat-tailed its returns are.

The result is a PROBABILITY between 0 and 1, not a Sharpe-like ratio: it is
never negative, and the conventional bar for significance is 0.95.

Everything here is in DAILY units. Annualised Sharpes are divided by sqrt(252)
on the way in; mixing the two would make the result meaningless.

N is the raw trial count. Neighbouring parameters give correlated results, so
the number of independent trials is lower and the deflation errs on the strict
side.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import NormalDist

import numpy as np
import pandas as pd

from quantlab.analytics.metrics import (
    MIN_STD,
    TRADING_DAYS_PER_YEAR,
    daily_returns,
    sharpe_ratio,
)
from quantlab.validation.sensitivity import SensitivityResult

EULER_GAMMA = 0.5772156649015329
MIN_RETURNS = 4  # sample kurtosis is undefined below this


@dataclass
class DeflatedSharpeResult:
    """The deflated Sharpe ratio and the inputs that produced it."""

    dsr: float                    # probability in [0, 1]
    n_trials: int
    sharpe_daily: float           # the strategy's own Sharpe
    expected_max_daily: float     # best Sharpe expected from luck alone


def expected_max_sharpe(trial_sharpes: np.ndarray) -> float:
    """
    Best Sharpe expected from N trials with no skill, given how widely the
    trials' Sharpes are spread. Same units as the input; needs N >= 2.
    """
    n = len(trial_sharpes)
    z = NormalDist().inv_cdf
    spread = float(np.std(trial_sharpes, ddof=1))
    return spread * (
        (1 - EULER_GAMMA) * z(1 - 1 / n) + EULER_GAMMA * z(1 - 1 / (n * math.e))
    )


def deflated_sharpe(
    equity: pd.Series,
    sensitivity: SensitivityResult,
    params: tuple[int, ...],
) -> DeflatedSharpeResult | None:
    """
    Deflate a strategy's Sharpe for the trials run in the sensitivity sweep.

    Args:
        equity:      equity curve of the strategy being judged
        sensitivity: the sweep, whose valid cells are the trials
        params:      the strategy's (row value, col value). If the sweep didn't
                     cover them, the strategy counts as one extra trial.

    Returns None when the DSR is undefined: no sweep (buy & hold), fewer than
    two trials, too few returns, or a strategy whose equity never moved.
    """
    trials = sensitivity.sharpes[~np.isnan(sensitivity.sharpes)]
    returns = daily_returns(equity.astype(float))
    if trials.size == 0 or len(returns) < MIN_RETURNS or returns.std(ddof=1) < MIN_STD:
        return None

    annual_sharpe = sharpe_ratio(returns)
    if not sensitivity.covers(params):
        trials = np.append(trials, annual_sharpe)
    if len(trials) < 2:
        return None

    to_daily = math.sqrt(TRADING_DAYS_PER_YEAR)
    sharpe = annual_sharpe / to_daily
    benchmark = expected_max_sharpe(trials / to_daily)

    skew = float(returns.skew())
    kurtosis = float(returns.kurt()) + 3  # pandas reports excess kurtosis

    # Variance of the Sharpe estimate, widened by skewed / fat-tailed returns.
    variance = 1 - skew * sharpe + (kurtosis - 1) / 4 * sharpe**2
    if not variance > 0:  # also catches NaN
        return None

    z_score = (sharpe - benchmark) * math.sqrt(len(returns) - 1) / math.sqrt(variance)
    return DeflatedSharpeResult(
        dsr=NormalDist().cdf(z_score),
        n_trials=len(trials),
        sharpe_daily=sharpe,
        expected_max_daily=benchmark,
    )
