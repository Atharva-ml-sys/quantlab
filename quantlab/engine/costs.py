"""
Transaction cost models — the detail most backtests ignore, and the reason
most "profitable" strategies lose money live.

Indian equity delivery trades attract brokerage, STT, exchange charges, SEBI
fees, stamp duty and GST. Together these run ~0.1-0.3% per round trip, which
quietly eats the edge of any high-frequency strategy. We model them explicitly
so a backtest tells the truth.

Rates are constants at the top so they're easy to update when regulations
change. Numbers reflect typical NSE delivery-equity charges (discount-broker
style) as of 2024-25.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from quantlab.engine.portfolio import Side


class CostModel(ABC):
    """
    Interface for any cost model. Given a trade, return the total charge and
    the effective fill price after slippage.
    """

    @abstractmethod
    def charges(self, side: Side, price: float, quantity: float) -> float:
        """Total transaction cost (fees + taxes) for one trade, in rupees."""

    @abstractmethod
    def fill_price(self, side: Side, price: float) -> float:
        """The price actually paid/received after slippage is applied."""


class ZeroCostModel(CostModel):
    """No costs, no slippage. Useful as a baseline to isolate strategy logic."""

    def charges(self, side: Side, price: float, quantity: float) -> float:
        return 0.0

    def fill_price(self, side: Side, price: float) -> float:
        return price


class IndianEquityCostModel(CostModel):
    """
    Realistic cost model for NSE delivery-equity (CNC) trades.

    Slippage: the market moves against you between decision and fill. We model
    it as a fixed fraction of price — you buy a touch higher, sell a touch
    lower than the quoted price.
    """

    # --- Rates (fractions of turnover unless noted) ---
    BROKERAGE_RATE = 0.0000     # many discount brokers: free for delivery
    STT_RATE = 0.001            # 0.1% on both buy and sell (delivery)
    EXCHANGE_RATE = 0.0000297   # NSE transaction charge
    SEBI_RATE = 0.000001        # ₹10 per crore
    STAMP_RATE_BUY = 0.00015    # 0.015%, buy side only
    GST_RATE = 0.18             # on (brokerage + exchange + SEBI)

    def __init__(self, slippage: float = 0.0005) -> None:
        """slippage: fraction of price lost to market movement (default 5 bps)."""
        self.slippage = slippage

    def charges(self, side: Side, price: float, quantity: float) -> float:
        turnover = price * quantity

        brokerage = turnover * self.BROKERAGE_RATE
        stt = turnover * self.STT_RATE
        exchange = turnover * self.EXCHANGE_RATE
        sebi = turnover * self.SEBI_RATE
        stamp = turnover * self.STAMP_RATE_BUY if side == Side.BUY else 0.0
        gst = (brokerage + exchange + sebi) * self.GST_RATE

        return brokerage + stt + exchange + sebi + stamp + gst

    def fill_price(self, side: Side, price: float) -> float:
        # Buying pushes you up, selling pushes you down.
        if side == Side.BUY:
            return price * (1 + self.slippage)
        return price * (1 - self.slippage)


class ForexCostModel(CostModel):
    """
    Simple forex cost model. Forex has no exchange fees or STT; the cost is the
    bid-ask spread, which we model as slippage. There's no separate 'charge'.
    """

    def __init__(self, slippage: float = 0.0001) -> None:
        # Forex spreads are typically tighter than equity slippage (~1 bp).
        self.slippage = slippage

    def charges(self, side: Side, price: float, quantity: float) -> float:
        return 0.0

    def fill_price(self, side: Side, price: float) -> float:
        if side == Side.BUY:
            return price * (1 + self.slippage)
        return price * (1 - self.slippage)