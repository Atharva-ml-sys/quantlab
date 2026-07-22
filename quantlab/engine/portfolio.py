"""
Portfolio accounting primitives: Order, Position, Portfolio.

These are the bookkeeping core of the backtest engine. They track what we
own, at what average cost, how much cash we hold, and what the whole account
is worth. Nothing here knows about strategies or candles — it's pure
accounting, which makes it easy to test in isolation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Side(str, Enum):
    """Direction of a trade."""

    BUY = "buy"
    SELL = "sell"


@dataclass
class Order:
    """
    An instruction to trade a quantity of a symbol in one direction.

    An order is just intent — it carries no price. Price is decided later,
    when the engine fills it against a future candle (this separation is what
    keeps look-ahead bias out).
    """

    symbol: str
    side: Side
    quantity: float

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError(f"Order quantity must be positive, got {self.quantity}")


@dataclass
class Position:
    """
    A holding in one symbol: how many units, and the average price paid.

    We track long positions only for now (quantity >= 0). Shorting comes later.
    `avg_price` is the cost basis used to compute realised profit on a sell.
    """

    symbol: str
    quantity: float = 0.0
    avg_price: float = 0.0

    @property
    def is_open(self) -> bool:
        return self.quantity > 0

    def add(self, quantity: float, price: float) -> None:
        """
        Add units at a given price, updating the weighted-average cost.

        Buying more shares blends the new price into the average:
            new_avg = (old_value + added_value) / total_quantity
        """
        if quantity <= 0:
            raise ValueError("Can only add a positive quantity")

        total_cost = self.avg_price * self.quantity + price * quantity
        self.quantity += quantity
        self.avg_price = total_cost / self.quantity

    def reduce(self, quantity: float) -> float:
        """
        Remove units (a sell). Returns the average cost of the units removed,
        which the caller uses to compute realised P&L. The average price of the
        remaining position does not change when you sell — only the quantity.
        """
        if quantity <= 0:
            raise ValueError("Can only reduce by a positive quantity")
        if quantity > self.quantity:
            raise ValueError(
                f"Cannot sell {quantity} units; only {self.quantity} held"
            )

        cost_basis = self.avg_price * quantity
        self.quantity -= quantity
        if self.quantity == 0:
            self.avg_price = 0.0
        return cost_basis


@dataclass
class Portfolio:
    """
    The account: cash plus open positions. Tracks realised P&L over time.

    "Realised" P&L is profit locked in by selling. "Unrealised" P&L is the
    paper gain/loss on positions still open, which depends on the current
    market price and is computed on demand via market_value / total_value.
    """

    cash: float
    positions: dict[str, Position] = field(default_factory=dict)
    realised_pnl: float = 0.0

    def position(self, symbol: str) -> Position:
        """Return the position for a symbol, creating an empty one if needed."""
        if symbol not in self.positions:
            self.positions[symbol] = Position(symbol=symbol)
        return self.positions[symbol]

    def buy(self, symbol: str, quantity: float, price: float, cost: float = 0.0) -> None:
        """
        Execute a buy: pay cash (price × quantity + transaction cost) and add
        the units to the position at the given price.
        """
        spend = price * quantity + cost
        if spend > self.cash + 1e-9:
            raise ValueError(
                f"Insufficient cash: need {spend:.2f}, have {self.cash:.2f}"
            )
        self.cash -= spend
        self.position(symbol).add(quantity, price)

    def sell(self, symbol: str, quantity: float, price: float, cost: float = 0.0) -> None:
        """
        Execute a sell: remove units from the position, receive cash
        (price × quantity − transaction cost), and book realised P&L against
        the average cost of the units sold.
        """
        pos = self.position(symbol)
        cost_basis = pos.reduce(quantity)         # avg cost of units sold
        proceeds = price * quantity - cost
        self.cash += proceeds
        self.realised_pnl += proceeds - cost_basis

    def market_value(self, prices: dict[str, float]) -> float:
        """Value of all open positions at the given current prices."""
        total = 0.0
        for symbol, pos in self.positions.items():
            if pos.is_open:
                total += pos.quantity * prices[symbol]
        return total

    def total_value(self, prices: dict[str, float]) -> float:
        """
        Total account value = cash + market value of positions.
        This is the number that goes on the equity curve.
        """
        return self.cash + self.market_value(prices)