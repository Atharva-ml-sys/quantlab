"""Quick check that the paper trading engine steps a portfolio correctly."""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quantlab.api.factory import build_strategy
from quantlab.paper.engine import PaperState, step_paper_portfolio

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")

SYMBOL = "RELIANCE.NS"


def main() -> None:
    # A fresh portfolio: all cash, no holdings.
    state = PaperState(
        symbol=SYMBOL,
        strategy="sma_crossover",
        params={"short_window": 20, "long_window": 50},
        cash=100_000.0,
        quantity=0.0,
        avg_price=0.0,
    )

    print(f"\nPaper trading step on {SYMBOL}")
    print(f"Starting: ₹{state.cash:,.0f} cash, {state.quantity:.0f} shares\n")

    strategy = build_strategy(state.symbol, state.strategy, state.params)
    result = step_paper_portfolio(state, strategy)

    print("=" * 50)
    print("STEP RESULT")
    print("=" * 50)
    print(f"  Live price       : ₹{result.price:,.2f}")
    print(f"  Signal           : {result.signal}")
    print(f"  Action           : {result.action_taken}")
    print(f"  Cash             : ₹{result.cash:,.2f}")
    print(f"  Holdings         : {result.quantity:.0f} shares")
    print(f"  Portfolio value  : ₹{result.portfolio_value:,.2f}")
    print(f"  Traded           : {'yes' if result.traded else 'no'}")
    print()


if __name__ == "__main__":
    main()