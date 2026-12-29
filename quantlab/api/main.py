"""
QuantLab API — a FastAPI backend exposing the backtesting engine, analytics,
and validation suite over HTTP.

This module is intentionally thin. Each endpoint validates input, calls the
existing quantlab modules, and serialises their dataclass results to JSON.
No trading, analytics, or validation logic lives here — that all stays in the
tested library code.
"""

from __future__ import annotations

import logging

import pandas as pd
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from quantlab.api.schemas import (
    HealthResponse,
    ParameterInfo,
    StrategyInfo,
    SymbolInfo,
)
from quantlab.data.reader import list_symbols
from fastapi import Depends, FastAPI, HTTPException, Request
from slowapi.errors import RateLimitExceeded

from quantlab.analytics.benchmark import compare_to_benchmark, run_benchmark
from quantlab.analytics.metrics import compute_metrics
from quantlab.api.auth import get_current_user, require_refresh_secret
from quantlab.api.cache import TTLCache
from quantlab.api.factory import StrategyError, build_strategy, strategy_class
from quantlab.api.limits import (
    HEAVY_LIMIT,
    PAPER_LIMIT,
    READ_LIMIT,
    limiter,
    rate_limit_handler,
)
from quantlab.api.schemas import (
    BacktestRequest,
    BacktestResponse,
    ComparisonResponse,
    EquityPoint,
    MetricsResponse,
    TradeRecord,
)
from quantlab.data.fetcher import FetchError
from quantlab.data.loader import ensure_symbol_loaded, refresh_symbol
from quantlab.data.reader import load_candles
from quantlab.engine.costs import IndianEquityCostModel
from quantlab.engine.engine import Engine
from itertools import product

from quantlab.validation.deflated_sharpe import deflated_sharpe
from quantlab.validation.montecarlo import monte_carlo
from quantlab.validation.regimes import regime_analysis
from quantlab.validation.sensitivity import parameter_sweep
from quantlab.validation.verdict import build_verdict
from quantlab.validation.walkforward import walk_forward
from quantlab.api.schemas import ValidationResponse, WalkForwardFold
from quantlab.paper.engine import step_paper_portfolio
from quantlab.paper.store import (
    apply_step,
    create_portfolio,
    get_portfolio,
    get_trades,
    list_portfolios,
    row_to_state,
)
from quantlab.api.schemas import (
    PaperCreateRequest,
    PaperPortfolioResponse,
    PaperStepResponse,
    PaperTradeRecord,
    RefreshError,
    RefreshResponse,
)

logger = logging.getLogger(__name__)

# How long the symbol list is reused before it is read from the database again.
SYMBOLS_CACHE_SECONDS = 60

app = FastAPI(
    title="QuantLab API",
    description="Backtesting & strategy research for Indian equities and forex.",
    version="0.1.0",
)

# Allow the Next.js dev server (and, later, the deployed frontend) to call us.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://quantlab-lyart.vercel.app",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Limits are applied per endpoint with @limiter.limit, which needs the endpoint
# to take a `request` argument.
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_handler)


# The strategies the API can run, described for the frontend to render forms.
STRATEGIES = [
    StrategyInfo(
        key="sma_crossover",
        name="SMA Crossover",
        description=(
            "Goes long when the short moving average crosses above the long "
            "one, exits when it crosses back below. A classic trend follower."
        ),
        parameters=[
            ParameterInfo(key="short_window", label="Short window",
                          default=20, min_value=2, max_value=100),
            ParameterInfo(key="long_window", label="Long window",
                          default=50, min_value=5, max_value=250),
        ],
    ),
    StrategyInfo(
        key="rsi_reversion",
        name="RSI Reversion",
        description=(
            "Buys when RSI drops below the oversold level, exits when it rises "
            "above the overbought level. Bets that stretched moves snap back."
        ),
        parameters=[
            ParameterInfo(key="period", label="RSI period",
                          default=14, min_value=2, max_value=50),
            ParameterInfo(key="oversold", label="Oversold",
                          default=30, min_value=5, max_value=50),
            ParameterInfo(key="overbought", label="Overbought",
                          default=70, min_value=50, max_value=95),
        ],
    ),
    StrategyInfo(
        key="macd_crossover",
        name="MACD Crossover",
        description=(
            "Goes long when the MACD line crosses above its signal line, exits "
            "when it crosses back below. A momentum trend follower."
        ),
        parameters=[
            ParameterInfo(key="fast", label="Fast EMA",
                          default=12, min_value=2, max_value=50),
            ParameterInfo(key="slow", label="Slow EMA",
                          default=26, min_value=5, max_value=100),
            ParameterInfo(key="signal", label="Signal EMA",
                          default=9, min_value=2, max_value=50),
        ],
    ),
    StrategyInfo(
        key="bollinger_reversion",
        name="Bollinger Reversion",
        description=(
            "Buys when the close drops below the lower Bollinger band, exits "
            "when it climbs back above the middle band (the moving average)."
        ),
        parameters=[
            ParameterInfo(key="period", label="Period",
                          default=20, min_value=2, max_value=100),
            ParameterInfo(key="num_std", label="Std devs",
                          default=2, min_value=1, max_value=4),
        ],
    ),
    StrategyInfo(
        key="buy_and_hold",
        name="Buy & Hold",
        description="Buys on the first candle and holds. The baseline to beat.",
        parameters=[],
    ),
]


def _param_label(strategy_key: str, param_key: str | None) -> str | None:
    """Human label for a strategy parameter, as shown in the frontend form."""
    if param_key is None:
        return None
    for info in STRATEGIES:
        if info.key == strategy_key:
            for p in info.parameters:
                if p.key == param_key:
                    return p.label
    return param_key


def _fetch_if_missing(symbol: str) -> int:
    """
    Fetch and store a symbol's full history if it isn't in the database.

    Returns the number of candles fetched (0 if it was already there). A
    ticker the data source has nothing for, or whose data fails the quality
    checks, becomes a 400 rather than a 500.
    """
    try:
        added = ensure_symbol_loaded(symbol)
    except FetchError as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Could not fetch data for {symbol} — it may be delisted or invalid. ({exc})",
        )
    if added:
        _symbols_cache.clear()   # so the new symbol is listed straight away
    return added


def _load_candles_or_fetch(symbol: str, start: str | None, end: str | None):
    """
    Load candles for a user-requested symbol, fetching it on demand if new.

    Symbols already in the database take the fast path: one query, exactly as
    before. Only when that comes back empty do we check whether the symbol is
    missing altogether and, if so, fetch its history and load again.
    """
    candles = load_candles(symbol, start=start, end=end)
    if not candles.empty:
        return candles

    if _fetch_if_missing(symbol):
        candles = load_candles(symbol, start=start, end=end)
    if candles.empty:
        raise HTTPException(
            status_code=404,
            detail=f"No data for {symbol} in the requested date range",
        )
    return candles


@app.get("/", response_model=HealthResponse)
def health() -> HealthResponse:
    """Liveness check — confirms the API is up."""
    return HealthResponse(status="ok", service="quantlab-api", version="0.1.0")


def _read_symbols() -> list[SymbolInfo]:
    """Read every instrument from the database."""
    df = list_symbols()
    return [
        SymbolInfo(
            ticker=row["ticker"],
            # NULL columns come back from pandas as NaN, which isn't a str.
            name=row["name"] if pd.notna(row["name"]) else None,
            exchange=row["exchange"] if pd.notna(row["exchange"]) else None,
            asset_type=row["asset_type"],
        )
        for _, row in df.iterrows()
    ]


_symbols_cache = TTLCache(_read_symbols, ttl=SYMBOLS_CACHE_SECONDS)


@app.get("/api/symbols", response_model=list[SymbolInfo])
@limiter.limit(READ_LIMIT)
def get_symbols(request: Request) -> list[SymbolInfo]:
    """List every instrument available in the database (cached briefly)."""
    return _symbols_cache.get()


@app.get("/api/strategies", response_model=list[StrategyInfo])
@limiter.limit(READ_LIMIT)
def get_strategies(request: Request) -> list[StrategyInfo]:
    """List the strategies the API can run, with their parameters."""
    return STRATEGIES
def _to_equity_points(curve) -> list[EquityPoint]:
    return [
        EquityPoint(date=str(row["date"].date()), equity=float(row["equity"]))
        for _, row in curve.iterrows()
    ]


@app.post("/api/backtest", response_model=BacktestResponse)
@limiter.limit(HEAVY_LIMIT)
def run_backtest(request: Request, req: BacktestRequest) -> BacktestResponse:
    """
    Run a full backtest and return equity curves, metrics, and comparison.
    Symbols not yet in the database are fetched on demand first.
    """
    candles = _load_candles_or_fetch(req.symbol, req.start, req.end)

    try:
        strategy = build_strategy(req.symbol, req.strategy, req.params)
    except StrategyError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    cost_model = IndianEquityCostModel(slippage=0.0005)
    result = Engine(strategy, cost_model, req.initial_cash).run(candles)

    metrics = compute_metrics(result.equity_curve)
    comparison = compare_to_benchmark(
        strategy_result=result, candles=candles, cost_model=cost_model,
        initial_cash=req.initial_cash, symbol=req.symbol, strategy_name=req.strategy,
    )
    benchmark = run_benchmark(candles, cost_model, req.initial_cash, req.symbol)

    period = f"{candles['date'].min().date()} to {candles['date'].max().date()}"

    return BacktestResponse(
        symbol=req.symbol,
        strategy=req.strategy,
        period=period,
        n_candles=len(candles),
        equity_curve=_to_equity_points(result.equity_curve),
        benchmark_curve=_to_equity_points(benchmark.equity_curve),
        trades=[
            TradeRecord(date=str(t.date.date()), side=t.side, quantity=t.quantity,
                        price=t.price, cost=t.cost)
            for t in result.trades
        ],
        metrics=MetricsResponse(
            total_return_pct=metrics.total_return_pct,
            cagr_pct=metrics.cagr_pct,
            volatility_pct=metrics.volatility_pct,
            sharpe=metrics.sharpe,
            sortino=metrics.sortino,
            max_drawdown_pct=metrics.max_drawdown_pct,
            max_drawdown_duration_days=metrics.max_drawdown_duration_days,
            n_days=metrics.n_days,
        ),
        comparison=ComparisonResponse(
            alpha_pct=comparison.alpha_pct,
            beats_benchmark=comparison.beats_benchmark,
            strategy_return=comparison.strategy_metrics.total_return_pct,
            benchmark_return=comparison.benchmark_metrics.total_return_pct,
            strategy_sharpe=comparison.strategy_metrics.sharpe,
            benchmark_sharpe=comparison.benchmark_metrics.sharpe,
            strategy_max_dd=comparison.strategy_metrics.max_drawdown_pct,
            benchmark_max_dd=comparison.benchmark_metrics.max_drawdown_pct,
        ),
    )
@app.post("/api/validate", response_model=ValidationResponse)
@limiter.limit(HEAVY_LIMIT)
def run_validation(request: Request, req: BacktestRequest) -> ValidationResponse:
    """
    Run the full validation suite (walk-forward, Monte Carlo, sensitivity,
    regimes) and return each result plus the combined robustness verdict.

    This is compute-heavy — it runs many backtests — so responses take a few
    seconds. Works for every strategy: each declares which two parameters the
    walk-forward search and the sensitivity heatmap vary (see Strategy); any
    other parameters stay at the values in the request.
    """
    try:
        cls = strategy_class(req.strategy)
        build_strategy(req.symbol, req.strategy, req.params)   # reject bad params early
    except StrategyError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    candles = _load_candles_or_fetch(req.symbol, req.start, req.end)

    cost_model = IndianEquityCostModel(slippage=0.0005)
    cash = req.initial_cash

    def make_strategy(overrides: dict | None = None):
        """The requested strategy, with some params optionally overridden."""
        return build_strategy(req.symbol, req.strategy, {**req.params, **(overrides or {})})

    sweep = cls.sweep_params            # e.g. ("period", "oversold"); () if none
    row_param = sweep[0] if sweep else None
    col_param = sweep[1] if sweep else None

    # 1. Walk-forward: search the strategy's grid on each training window.
    grid = list(product(*cls.walkforward_grid)) if sweep else [()]
    wf = walk_forward(candles, req.symbol, cost_model, cash, grid,
                      train_size=200, test_size=80, step=80,
                      make_strategy=make_strategy, param_names=sweep)

    # 2. Monte Carlo
    strategy = make_strategy()
    result = Engine(strategy, cost_model, cash).run(candles)
    orig_return = compute_metrics(result.equity_curve).total_return_pct
    mc = monte_carlo(result.trades, orig_return, n_simulations=2000)

    # Benchmark gate: the same full-period run, against buy & hold. Kept out of
    # the robustness score — it answers "was it worth doing", not "is it robust".
    comparison = compare_to_benchmark(
        strategy_result=result, candles=candles, cost_model=cost_model,
        initial_cash=cash, symbol=req.symbol, strategy_name=req.strategy,
    )

    # 3. Sensitivity: sweep the strategy's two main params.
    rows, cols = cls.sensitivity_grid if sweep else ([], [])
    sens = parameter_sweep(candles, req.symbol, cost_model, cash,
                           shorts=rows, longs=cols, make_strategy=make_strategy,
                           row_param=row_param or "", col_param=col_param or "")

    # 4. Regimes
    reg = regime_analysis(
        candles, req.symbol,
        strategy_factory=make_strategy,
        cost_model=cost_model, cash=cash, window=60,
    )

    # Deflated Sharpe: the requested params' Sharpe, discounted for the sweep's
    # trials. Read the params off the strategy so omitted ones use its defaults.
    dsr = deflated_sharpe(
        result.equity_curve["equity"], sens,
        params=tuple(getattr(strategy, name) for name in sweep),
    )

    verdict = build_verdict(wf, mc, sens, reg)

    # Convert the sensitivity numpy grid to nested lists with None for NaN.
    import numpy as np
    surface = [
        [None if np.isnan(v) else round(float(v), 2) for v in row]
        for row in sens.returns
    ]

    return ValidationResponse(
        symbol=req.symbol,
        strategy=req.strategy,
        wf_folds=[
            WalkForwardFold(
                fold_index=f.fold_index,
                best_params=list(f.best_params),
                in_sample_return=f.in_sample_return,
                out_of_sample_return=f.out_of_sample_return,
            )
            for f in wf.folds
        ],
        wf_avg_in_sample=wf.avg_in_sample,
        wf_avg_out_of_sample=wf.avg_out_of_sample,
        wf_degradation=wf.degradation,
        mc_n_trades=mc.n_trades,
        mc_median_return=mc.return_median,
        mc_return_p5=mc.return_p5,
        mc_return_p95=mc.return_p95,
        mc_prob_profit=mc.prob_profit,
        sens_shorts=sens.shorts,
        sens_longs=sens.longs,
        sens_row_param=_param_label(req.strategy, row_param),
        sens_col_param=_param_label(req.strategy, col_param),
        sens_surface=surface,
        sens_profitable_pct=sens.profitable_fraction,
        sens_best_params=list(sens.best_params),
        regimes=[
            {
                "regime": p.regime,
                "strategy_return": round(p.strategy_return, 2),
                "benchmark_return": round(p.benchmark_return, 2),
                "n_windows": p.n_windows,
            }
            for p in reg.performances
        ],
        verdict_score=verdict.score,
        verdict_walk_forward_ok=verdict.walk_forward_ok,
        verdict_monte_carlo_ok=verdict.monte_carlo_ok,
        verdict_sensitivity_ok=verdict.sensitivity_ok,
        verdict_regime_ok=verdict.regime_ok,
        verdict_notes=verdict.notes,
        verdict_beats_benchmark=comparison.beats_benchmark,
        verdict_alpha_pct=comparison.alpha_pct,
        verdict_deflated_sharpe=dsr.dsr if dsr else None,
        verdict_dsr_trials=dsr.n_trials if dsr else None,
    )
# ---------------------------------------------------------------------------
# Paper trading endpoints
# ---------------------------------------------------------------------------


def _to_paper_response(row: dict) -> PaperPortfolioResponse:
    """Build the API response for a paper portfolio from its stored row."""
    cash = float(row["cash"])
    qty = float(row["quantity"])
    last_price = row.get("last_price")
    avg_price = float(row["avg_price"])

    # Value the holdings at the last known price, falling back to entry price.
    mark = float(last_price) if last_price else avg_price
    value = cash + qty * mark
    initial = float(row["initial_cash"])
    total_return = (value / initial - 1) * 100 if initial > 0 else 0.0

    trades = get_trades(row["id"])

    return PaperPortfolioResponse(
        id=row["id"],
        symbol=row["symbol"],
        strategy=row["strategy"],
        params=row["params"] or {},
        initial_cash=initial,
        cash=cash,
        quantity=qty,
        avg_price=avg_price,
        last_price=float(last_price) if last_price else None,
        last_signal=row.get("last_signal"),
        portfolio_value=value,
        total_return_pct=total_return,
        created_at=str(row["created_at"]),
        updated_at=str(row["updated_at"]),
        trades=[
            PaperTradeRecord(
                date=str(t["date"]), side=t["side"],
                quantity=float(t["quantity"]), price=float(t["price"]),
                cash_after=float(t["cash_after"]),
            )
            for t in trades
        ],
    )


@app.post("/api/paper/create", response_model=PaperPortfolioResponse)
@limiter.limit(PAPER_LIMIT)
def paper_create(
    request: Request, req: PaperCreateRequest, user_id: str = Depends(get_current_user),
) -> PaperPortfolioResponse:
    """
    Create a paper trading portfolio for the current user, for any strategy. The symbol's
    history is fetched on demand if it isn't stored yet, since each step
    computes its signal from that history.
    """
    try:
        build_strategy(req.symbol, req.strategy, req.params)   # reject bad params early
    except StrategyError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    _fetch_if_missing(req.symbol)
    row = create_portfolio(
        user_id, req.symbol, req.strategy, req.params, req.initial_cash,
    )
    return _to_paper_response(row)


@app.get("/api/paper", response_model=list[PaperPortfolioResponse])
@limiter.limit(PAPER_LIMIT)
def paper_list(
    request: Request, user_id: str = Depends(get_current_user),
) -> list[PaperPortfolioResponse]:
    """List the current user's paper portfolios, newest first."""
    return [_to_paper_response(row) for row in list_portfolios(user_id)]


@app.get("/api/paper/{portfolio_id}", response_model=PaperPortfolioResponse)
@limiter.limit(PAPER_LIMIT)
def paper_get(
    request: Request, portfolio_id: str, user_id: str = Depends(get_current_user),
) -> PaperPortfolioResponse:
    """Get one of the current user's paper portfolios with its trade history."""
    row = get_portfolio(portfolio_id, user_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return _to_paper_response(row)


@app.post("/api/paper/{portfolio_id}/step", response_model=PaperStepResponse)
@limiter.limit(PAPER_LIMIT)
def paper_step(
    request: Request, portfolio_id: str, user_id: str = Depends(get_current_user),
) -> PaperStepResponse:
    """
    Advance a paper portfolio by one live price observation: fetch the current
    price, compute the signal, act on it, and persist the result.
    """
    row = get_portfolio(portfolio_id, user_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    state = row_to_state(row)
    try:
        strategy = build_strategy(state.symbol, state.strategy, state.params)
    except StrategyError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    result = step_paper_portfolio(state, strategy)

    # Determine which side (if any) was traded, for the trade log.
    side = None
    if result.traded:
        side = "buy" if result.signal == "buy" else "sell"

    updated = apply_step(
        portfolio_id, user_id, result, price=result.price,
        signal=result.signal, traded=result.traded, side=side,
    )

    return PaperStepResponse(
        price=result.price,
        signal=result.signal,
        action_taken=result.action_taken,
        traded=result.traded,
        portfolio=_to_paper_response(updated),
    )


# ---------------------------------------------------------------------------
# Admin endpoints
# ---------------------------------------------------------------------------


@app.post(
    "/api/admin/refresh-data",
    response_model=RefreshResponse,
    dependencies=[Depends(require_refresh_secret)],
)
def refresh_data() -> RefreshResponse:
    """
    Top up every stored symbol with its new candles. Called daily by a cron
    job. One symbol failing is reported in `errors` and doesn't stop the rest.
    """
    summary = RefreshResponse(symbols_updated=0, candles_added=0, skipped=0)
    for row in list_symbols().itertuples(index=False):
        try:
            added = refresh_symbol(row.ticker, row.id)
        except FetchError as exc:
            logger.warning("Refresh failed for %s: %s", row.ticker, exc)
            summary.errors.append(RefreshError(symbol=row.ticker, error=str(exc)))
        except Exception as exc:  # noqa: BLE001 — one symbol must not stop the rest
            # Unexpected, so the message may hold internals: keep it in the logs.
            logger.exception("Refresh failed for %s", row.ticker)
            summary.errors.append(RefreshError(
                symbol=row.ticker, error=f"{type(exc).__name__} (see server logs)",
            ))
        else:
            if added:
                summary.symbols_updated += 1
                summary.candles_added += added
            else:
                summary.skipped += 1
    return summary
