"""
API schemas — the request and response shapes for the QuantLab API.

Pydantic models here define exactly what the API accepts and returns, and
FastAPI uses them for automatic validation and documentation. They are a thin
translation layer: internal dataclasses (PerformanceMetrics, etc.) get mapped
into these for JSON transport, keeping the engine and analytics unaware of the
web.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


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