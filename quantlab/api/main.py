"""
QuantLab API — a FastAPI backend exposing the backtesting engine, analytics,
and validation suite over HTTP.

This module is intentionally thin. Each endpoint validates input, calls the
existing quantlab modules, and serialises their dataclass results to JSON.
No trading, analytics, or validation logic lives here — that all stays in the
tested library code.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from quantlab.api.schemas import (
    HealthResponse,
    ParameterInfo,
    StrategyInfo,
    SymbolInfo,
)
from quantlab.data.reader import list_symbols
from fastapi import FastAPI, HTTPException

from quantlab.analytics.benchmark import compare_to_benchmark, run_benchmark
from quantlab.analytics.metrics import compute_metrics
from quantlab.api.factory import StrategyError, build_strategy
from quantlab.api.schemas import (
    BacktestRequest,
    BacktestResponse,
    ComparisonResponse,
    EquityPoint,
    MetricsResponse,
    TradeRecord,
)
from quantlab.data.reader import load_candles
from quantlab.engine.costs import IndianEquityCostModel
from quantlab.engine.engine import Engine
from itertools import product

from quantlab.validation.montecarlo import monte_carlo
from quantlab.validation.regimes import regime_analysis
from quantlab.validation.sensitivity import parameter_sweep
from quantlab.validation.verdict import build_verdict
from quantlab.validation.walkforward import walk_forward
from quantlab.strategies.builtin import SmaCrossover
from quantlab.api.schemas import ValidationResponse, WalkForwardFold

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
        key="buy_and_hold",
        name="Buy & Hold",
        description="Buys on the first candle and holds. The baseline to beat.",
        parameters=[],
    ),
]


@app.get("/", response_model=HealthResponse)
def health() -> HealthResponse:
    """Liveness check — confirms the API is up."""
    return HealthResponse(status="ok", service="quantlab-api", version="0.1.0")


@app.get("/api/symbols", response_model=list[SymbolInfo])
def get_symbols() -> list[SymbolInfo]:
    """List every instrument available in the database."""
    df = list_symbols()
    return [
        SymbolInfo(
            ticker=row["ticker"],
            name=row["name"],
            exchange=row["exchange"],
            asset_type=row["asset_type"],
        )
        for _, row in df.iterrows()
    ]


@app.get("/api/strategies", response_model=list[StrategyInfo])
def get_strategies() -> list[StrategyInfo]:
    """List the strategies the API can run, with their parameters."""
    return STRATEGIES
def _to_equity_points(curve) -> list[EquityPoint]:
    return [
        EquityPoint(date=str(row["date"].date()), equity=float(row["equity"]))
        for _, row in curve.iterrows()
    ]


@app.post("/api/backtest", response_model=BacktestResponse)
def run_backtest(req: BacktestRequest) -> BacktestResponse:
    """Run a full backtest and return equity curves, metrics, and comparison."""
    candles = load_candles(req.symbol, start=req.start, end=req.end)
    if candles.empty:
        raise HTTPException(status_code=404, detail=f"No data for {req.symbol}")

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
def run_validation(req: BacktestRequest) -> ValidationResponse:
    """
    Run the full validation suite (walk-forward, Monte Carlo, sensitivity,
    regimes) and return each result plus the combined robustness verdict.

    This is compute-heavy — it runs many backtests — so responses take a few
    seconds. Currently supports the SMA crossover strategy.
    """
    if req.strategy != "sma_crossover":
        raise HTTPException(
            status_code=400,
            detail="Validation currently supports only sma_crossover.",
        )

    candles = load_candles(req.symbol, start=req.start, end=req.end)
    if candles.empty:
        raise HTTPException(status_code=404, detail=f"No data for {req.symbol}")

    cost_model = IndianEquityCostModel(slippage=0.0005)
    cash = req.initial_cash
    short = int(req.params.get("short_window", 20))
    long = int(req.params.get("long_window", 50))

    # 1. Walk-forward
    grid = [(s, l) for s, l in product([10, 15, 20, 25], [40, 50, 60]) if s < l]
    wf = walk_forward(candles, req.symbol, cost_model, cash, grid,
                      train_size=200, test_size=80, step=80)

    # 2. Monte Carlo
    result = Engine(SmaCrossover(req.symbol, short, long), cost_model, cash).run(candles)
    orig_return = compute_metrics(result.equity_curve).total_return_pct
    mc = monte_carlo(result.trades, orig_return, n_simulations=2000)

    # 3. Sensitivity
    sens = parameter_sweep(candles, req.symbol, cost_model, cash,
                           shorts=[5, 10, 15, 20, 25, 30], longs=[40, 50, 60, 70, 80])

    # 4. Regimes
    reg = regime_analysis(
        candles, req.symbol,
        strategy_factory=lambda: SmaCrossover(req.symbol, short, long),
        cost_model=cost_model, cash=cash, window=60,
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
    )