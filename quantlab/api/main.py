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

app = FastAPI(
    title="QuantLab API",
    description="Backtesting & strategy research for Indian equities and forex.",
    version="0.1.0",
)

# Allow the Next.js dev server (and, later, the deployed frontend) to call us.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # tighten for production in Phase 6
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