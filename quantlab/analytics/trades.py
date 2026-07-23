"""
Trade-level analytics — what the equity curve can't tell you.

The equity curve shows the path; these metrics show the behaviour that
produced it. A strategy that wins 40% of the time can be highly profitable if
its winners are large and losers small — trend followers look exactly like
this, and a win-rate-only view would wrongly condemn them.

Fills are paired into round trips (a buy and its closing sell). Our strategies
enter and exit whole positions, so pairing is sequential. Partial exits would
need FIFO lot matching; that is a documented limitation, not an oversight.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from quantlab.engine.engine import Trade


@dataclass
class RoundTrip:
    """One completed buy-then-sell cycle."""

    entry_date: pd.Timestamp
    exit_date: pd.Timestamp
    quantity: float
    entry_price: float
    exit_price: float
    costs: float

    @property
    def gross_pnl(self) -> float:
        return (self.exit_price - self.entry_price) * self.quantity

    @property
    def net_pnl(self) -> float:
        """Profit after the transaction costs of both legs."""
        return self.gross_pnl - self.costs

    @property
    def return_pct(self) -> float:
        invested = self.entry_price * self.quantity
        return (self.net_pnl / invested * 100) if invested else 0.0

    @property
    def holding_days(self) -> int:
        return int((self.exit_date - self.entry_date).days)

    @property
    def is_win(self) -> bool:
        return self.net_pnl > 0


@dataclass
class TradeMetrics:
    """Behavioural report card derived from completed round trips."""

    n_round_trips: int
    n_wins: int
    n_losses: int
    win_rate_pct: float
    profit_factor: float
    avg_win: float
    avg_loss: float
    largest_win: float
    largest_loss: float
    avg_holding_days: float
    total_costs: float
    exposure_pct: float
    open_position_at_end: bool

    def summary(self) -> str:
        pf = "inf" if self.profit_factor == float("inf") else f"{self.profit_factor:.2f}"
        return "\n".join([
            f"  Round trips        : {self.n_round_trips}"
            f" ({self.n_wins} wins, {self.n_losses} losses)",
            f"  Win rate           : {self.win_rate_pct:.1f}%",
            f"  Profit factor      : {pf}",
            f"  Average win        : ₹{self.avg_win:,.2f}",
            f"  Average loss       : ₹{self.avg_loss:,.2f}",
            f"  Largest win        : ₹{self.largest_win:,.2f}",
            f"  Largest loss       : ₹{self.largest_loss:,.2f}",
            f"  Avg holding period : {self.avg_holding_days:.1f} days",
            f"  Total costs paid   : ₹{self.total_costs:,.2f}",
            f"  Time in market     : {self.exposure_pct:.1f}%",
            f"  Still holding      : {'yes' if self.open_position_at_end else 'no'}",
        ])


def build_round_trips(trades: list[Trade]) -> tuple[list[RoundTrip], bool]:
    """
    Pair buy fills with their closing sell fills.

    Returns the completed round trips plus a flag for whether a position was
    still open when the backtest ended (an unclosed buy). That open position's
    unrealised P&L lives in the equity curve, not here — trade metrics only
    describe closed business.
    """
    round_trips: list[RoundTrip] = []
    open_buy: Trade | None = None

    for fill in trades:
        if fill.side == "buy":
            open_buy = fill
        elif fill.side == "sell" and open_buy is not None:
            round_trips.append(
                RoundTrip(
                    entry_date=open_buy.date,
                    exit_date=fill.date,
                    quantity=min(open_buy.quantity, fill.quantity),
                    entry_price=open_buy.price,
                    exit_price=fill.price,
                    costs=open_buy.cost + fill.cost,
                )
            )
            open_buy = None

    return round_trips, open_buy is not None


def compute_trade_metrics(
    trades: list[Trade], equity_curve: pd.DataFrame
) -> TradeMetrics:
    """
    Build the trade-level report card.

    `exposure_pct` is the share of candles spent holding a position — a
    strategy that earns well while in the market only 30% of the time is more
    capital-efficient than one that must stay invested throughout.
    """
    round_trips, still_open = build_round_trips(trades)

    wins = [rt for rt in round_trips if rt.is_win]
    losses = [rt for rt in round_trips if not rt.is_win]

    gross_profit = sum(rt.net_pnl for rt in wins)
    gross_loss = abs(sum(rt.net_pnl for rt in losses))

    if gross_loss > 0:
        profit_factor = gross_profit / gross_loss
    elif gross_profit > 0:
        profit_factor = float("inf")   # winners only — no losses to divide by
    else:
        profit_factor = 0.0

    # Exposure: count candles between each entry and exit, plus any open tail.
    n_candles = len(equity_curve)
    days_in_market = 0
    if n_candles and not equity_curve.empty:
        dates = pd.to_datetime(equity_curve["date"])
        for rt in round_trips:
            days_in_market += int(
                ((dates >= rt.entry_date) & (dates <= rt.exit_date)).sum()
            )
        if still_open and trades:
            last_buy = [t for t in trades if t.side == "buy"][-1]
            days_in_market += int((dates >= last_buy.date).sum())

    return TradeMetrics(
        n_round_trips=len(round_trips),
        n_wins=len(wins),
        n_losses=len(losses),
        win_rate_pct=(len(wins) / len(round_trips) * 100) if round_trips else 0.0,
        profit_factor=profit_factor,
        avg_win=(gross_profit / len(wins)) if wins else 0.0,
        avg_loss=(-gross_loss / len(losses)) if losses else 0.0,
        largest_win=max((rt.net_pnl for rt in wins), default=0.0),
        largest_loss=min((rt.net_pnl for rt in losses), default=0.0),
        avg_holding_days=(
            sum(rt.holding_days for rt in round_trips) / len(round_trips)
            if round_trips else 0.0
        ),
        total_costs=sum(t.cost for t in trades),
        exposure_pct=(days_in_market / n_candles * 100) if n_candles else 0.0,
        open_position_at_end=still_open,
    )