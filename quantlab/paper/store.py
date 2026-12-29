"""
Persistence for paper portfolios — the read/write layer over Supabase.

Paper portfolios need to survive between sessions: you create one, step it
forward over days, and expect it to remember its cash, position, and trade
history. This module is the only place that talks to the paper_portfolios and
paper_trades tables, keeping that SQL out of the engine and the API.

The backend's Supabase client bypasses Row Level Security, so every portfolio
query here must filter by user_id itself.
"""

from __future__ import annotations

from quantlab.data.db import get_supabase
from quantlab.paper.engine import PaperState


def create_portfolio(user_id: str, symbol: str, strategy: str, params: dict,
                     initial_cash: float) -> dict:
    """Create a new paper portfolio owned by a user and return its stored row."""
    sb = get_supabase()
    row = {
        "user_id": user_id,
        "symbol": symbol,
        "strategy": strategy,
        "params": params,
        "initial_cash": initial_cash,
        "cash": initial_cash,
        "quantity": 0,
        "avg_price": 0,
    }
    result = sb.table("paper_portfolios").insert(row).execute()
    return result.data[0]


def get_portfolio(portfolio_id: str, user_id: str) -> dict | None:
    """Fetch a user's portfolio by id, or None if it isn't theirs or doesn't exist."""
    sb = get_supabase()
    result = (
        sb.table("paper_portfolios")
        .select("*")
        .eq("id", portfolio_id)
        .eq("user_id", user_id)
        .execute()
    )
    return result.data[0] if result.data else None


def list_portfolios(user_id: str) -> list[dict]:
    """Return a user's paper portfolios, newest first."""
    sb = get_supabase()
    result = (
        sb.table("paper_portfolios")
        .select("*")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .execute()
    )
    return result.data


def get_trades(portfolio_id: str) -> list[dict]:
    """
    Return the trade log for a portfolio, oldest first. Trades have no owner of
    their own, so callers must already have checked the portfolio's.
    """
    sb = get_supabase()
    result = (
        sb.table("paper_trades")
        .select("*")
        .eq("portfolio_id", portfolio_id)
        .order("date", desc=False)
        .execute()
    )
    return result.data


def row_to_state(row: dict) -> PaperState:
    """Convert a stored portfolio row into a PaperState for the engine."""
    return PaperState(
        symbol=row["symbol"],
        strategy=row["strategy"],
        params=row["params"] or {},
        cash=float(row["cash"]),
        quantity=float(row["quantity"]),
        avg_price=float(row["avg_price"]),
    )


def apply_step(portfolio_id: str, user_id: str, result, price: float,
               signal: str, traded: bool, side: str | None = None) -> dict:
    """
    Persist the outcome of an engine step: update the portfolio row, and if a
    trade happened, append it to the trade log.
    """
    sb = get_supabase()

    # Update the portfolio's live position.
    sb.table("paper_portfolios").update({
        "cash": result.cash,
        "quantity": result.quantity,
        "avg_price": result.avg_price,
        "last_price": price,
        "last_signal": signal,
        "updated_at": "now()",
    }).eq("id", portfolio_id).eq("user_id", user_id).execute()

    # Record the trade, if one occurred.
    if traded and side is not None:
        sb.table("paper_trades").insert({
            "portfolio_id": portfolio_id,
            "side": side,
            "quantity": result.trade_quantity,
            "price": price,
            "cash_after": result.cash,
        }).execute()

    return get_portfolio(portfolio_id, user_id)