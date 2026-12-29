"""
API schemas — the request and response shapes for the QuantLab API.

Pydantic models here define exactly what the API accepts and returns, and
FastAPI uses them for automatic validation and documentation. They are a thin
translation layer: internal dataclasses (PerformanceMetrics, etc.) get mapped
into these for JSON transport, keeping the engine and analytics unaware of the
web.
"""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


def _normalise_ticker(value: str) -> str:
    """Tickers are stored upper-case ('reliance.ns' -> 'RELIANCE.NS')."""
    value = value.strip().upper()
    if not value:
        raise ValueError("symbol must not be empty")
    return value


class SymbolInfo(BaseModel):
    """One tradeable instrument."""

    ticker: str
    name: str | None = None
    exchange: str | None = None
    asset_type: str


class StrategyInfo(BaseModel):
    """A strategy the API can run, with its tunable parameters."""

    key: str                      # 'sma_crossover', 'buy_and_hold'
    name: str                     # human-readable
    description: str
    parameters: list[ParameterInfo]


class ParameterInfo(BaseModel):
    """One tunable parameter of a strategy."""

    key: str
    label: str
    default: int
    min_value: int
    max_value: int


# Pydantic needs this to resolve the forward reference above.
StrategyInfo.model_rebuild()


class HealthResponse(BaseModel):
    """Simple liveness signal."""

    status: str
    service: str
    version: str
# ---------------------------------------------------------------------------
# Backtest request & response
# ---------------------------------------------------------------------------


class BacktestRequest(BaseModel):
    """What the frontend sends to run a backtest."""

    symbol: str = Field(..., examples=["RELIANCE.NS"])
    strategy: str = Field(..., examples=["sma_crossover"])
    params: dict[str, int] = Field(default_factory=dict, examples=[{"short_window": 20, "long_window": 50}])
    start: str | None = Field(None, examples=["2023-01-01"])
    end: str | None = Field(None, examples=["2024-12-31"])
    initial_cash: float = Field(100_000.0, gt=0)

    @field_validator("symbol")
    @classmethod
    def _symbol(cls, v: str) -> str:
        return _normalise_ticker(v)


class EquityPoint(BaseModel):
    """One point on an equity curve."""

    date: str
    equity: float


class TradeRecord(BaseModel):
    """One executed fill, for plotting markers."""

    date: str
    side: str
    quantity: float
    price: float
    cost: float


class MetricsResponse(BaseModel):
    """The performance report card, flattened for JSON."""

    total_return_pct: float
    cagr_pct: float
    volatility_pct: float
    sharpe: float
    sortino: float
    max_drawdown_pct: float
    max_drawdown_duration_days: int
    n_days: int


class ComparisonResponse(BaseModel):
    """Strategy vs benchmark headline numbers."""

    alpha_pct: float
    beats_benchmark: bool
    strategy_return: float
    benchmark_return: float
    strategy_sharpe: float
    benchmark_sharpe: float
    strategy_max_dd: float
    benchmark_max_dd: float


class BacktestResponse(BaseModel):
    """The complete result of a backtest run."""

    symbol: str
    strategy: str
    period: str
    n_candles: int
    equity_curve: list[EquityPoint]
    benchmark_curve: list[EquityPoint]
    trades: list[TradeRecord]
    metrics: MetricsResponse
    comparison: ComparisonResponse
# ---------------------------------------------------------------------------
# Validation request & response
# ---------------------------------------------------------------------------


class WalkForwardFold(BaseModel):
    """One walk-forward fold's result."""

    fold_index: int
    best_params: list[int]
    in_sample_return: float
    out_of_sample_return: float


class ValidationResponse(BaseModel):
    """The full validation suite result for a strategy."""

    symbol: str
    strategy: str

    # Walk-forward
    wf_folds: list[WalkForwardFold]
    wf_avg_in_sample: float
    wf_avg_out_of_sample: float
    wf_degradation: float

    # Monte Carlo
    mc_n_trades: int
    mc_median_return: float
    mc_return_p5: float
    mc_return_p95: float
    mc_prob_profit: float

    # Sensitivity
    # Row/column values of the two swept params (SMA-era names kept for
    # compatibility) and those params' labels; labels are None if nothing swept.
    sens_shorts: list[int]
    sens_longs: list[int]
    sens_row_param: str | None = None
    sens_col_param: str | None = None
    sens_surface: list[list[float | None]]   # returns grid; None = invalid cell
    sens_profitable_pct: float
    sens_best_params: list[int]

    # Regimes
    regimes: list[dict]

    # Verdict
    verdict_score: int
    verdict_walk_forward_ok: bool
    verdict_monte_carlo_ok: bool
    verdict_sensitivity_ok: bool
    verdict_regime_ok: bool
    verdict_notes: list[str]

    # Benchmark gate — deliberately outside the 0-4 score. A strategy can be
    # robust (passes every test) and still be worse than just holding the asset.
    verdict_beats_benchmark: bool
    verdict_alpha_pct: float    # full-period total return minus buy & hold, pp

    # Deflated Sharpe — also outside the score. A probability (0-1) that the
    # Sharpe beats what luck alone would give across the trials run; 0.95+ is
    # the usual bar. Both are None when undefined (e.g. nothing to sweep).
    verdict_deflated_sharpe: float | None = None
    verdict_dsr_trials: int | None = None
# ---------------------------------------------------------------------------
# Paper trading
# ---------------------------------------------------------------------------


class PaperCreateRequest(BaseModel):
    """Create a new paper trading portfolio."""

    symbol: str = Field(..., examples=["RELIANCE.NS"])
    strategy: str = Field("sma_crossover", examples=["sma_crossover"])
    params: dict[str, int] = Field(default_factory=lambda: {"short_window": 20, "long_window": 50})
    initial_cash: float = Field(100_000.0, gt=0)

    @field_validator("symbol")
    @classmethod
    def _symbol(cls, v: str) -> str:
        return _normalise_ticker(v)


class PaperTradeRecord(BaseModel):
    """One paper trade."""

    date: str
    side: str
    quantity: float
    price: float
    cash_after: float


class PaperPortfolioResponse(BaseModel):
    """A paper portfolio's current state plus its trade history."""

    id: str
    symbol: str
    strategy: str
    params: dict
    initial_cash: float
    cash: float
    quantity: float
    avg_price: float
    last_price: float | None = None
    last_signal: str | None = None
    portfolio_value: float
    total_return_pct: float
    created_at: str
    updated_at: str
    trades: list[PaperTradeRecord] = Field(default_factory=list)


class PaperStepResponse(BaseModel):
    """The result of stepping a paper portfolio forward once."""

    price: float
    signal: str
    action_taken: str
    traded: bool
    portfolio: PaperPortfolioResponse


# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------


class RefreshError(BaseModel):
    """One symbol that could not be refreshed, and why."""

    symbol: str
    error: str


class RefreshResponse(BaseModel):
    """Summary of a market-data refresh."""

    symbols_updated: int   # symbols that gained at least one candle
    candles_added: int
    skipped: int           # symbols already up to date
    errors: list[RefreshError] = Field(default_factory=list)
