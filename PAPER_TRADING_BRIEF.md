# QuantLab — Paper Trading Page (Build Brief for Claude Code)

Add a **Paper Trading** page to the existing QuantLab frontend. This is a new
feature alongside the existing backtest dashboard — same visual language, same
components style. Do NOT change the existing dashboard; add to it.

**Critical:** match the existing design exactly — pure-black background
(`#000000`), teal accent (`#4fe0cb`), bold uppercase terminal typography, flat
connected panels with hairline dividers, sharp corners, JetBrains Mono for all
numbers. Reuse the existing CSS tokens/components. It must look like the same
product, not a bolted-on page. Never look templated or AI-generated.

---

## What paper trading is (context)

The backtest replays history; paper trading runs a strategy *forward* on live
prices with virtual money. The user creates a paper portfolio (₹100,000
virtual), then repeatedly "steps" it — each step fetches the current live price,
computes the SMA signal, and buys / sells / holds against the virtual
portfolio. It persists in the backend across sessions. It's forward-testing:
the honest sequel to a backtest.

---

## Navigation

Add a way to switch between the existing **Backtest** view and the new **Paper
Trading** view. A minimal segmented toggle in (or just under) the command bar is
ideal — two items, "Backtest" and "Paper", teal underline on the active one.
Keep it subtle and terminal-like; don't add a heavy nav bar.

---

## API (backend already built, running at NEXT_PUBLIC_API_URL)

**POST `/api/paper/create`** — body:
```json
{ "symbol": "RELIANCE.NS", "strategy": "sma_crossover",
  "params": {"short_window": 20, "long_window": 50}, "initial_cash": 100000 }
```
Returns a portfolio object (see shape below).

**GET `/api/paper`** — list of all portfolios (newest first), same object shape.

**GET `/api/paper/{id}`** — one portfolio with its trades.

**POST `/api/paper/{id}/step`** — advances the portfolio one live observation.
Returns `{ price, signal, action_taken, traded, portfolio }`. This call hits
yfinance so it can take a few seconds — show a loading state.

**Portfolio object shape:**
```json
{
  "id": "uuid", "symbol": "RELIANCE.NS", "strategy": "sma_crossover",
  "params": {...}, "initial_cash": 100000, "cash": 100000,
  "quantity": 0, "avg_price": 0, "last_price": 1307.8, "last_signal": "sell",
  "portfolio_value": 100000, "total_return_pct": 0.0,
  "created_at": "...", "updated_at": "...",
  "trades": [ { "date": "...", "side": "buy", "quantity": 10, "price": 1300, "cash_after": 87000 } ]
}
```

---

## Page layout

**Create panel** (top) — a compact form to start a new paper portfolio:
- Symbol selector (reuse the existing symbol dropdown, populated from `/api/symbols`)
- Strategy (fixed to "SMA Crossover" for now) + short/long param inputs
- Initial cash (default 100000)
- A teal "Create Portfolio" button

**Portfolio panel** (main) — once a portfolio is selected/created, show:
- A header row with the symbol, strategy, and a live status dot
- Big metric cells (divided hairline row, like the Performance panel): **Portfolio Value**, **Total Return %** (green/red), **Cash**, **Position** (quantity + avg price)
- A prominent **"Step Forward"** button (teal) that calls `/api/paper/{id}/step` — on click, show a loading state (it fetches a live price), then update all the numbers. Show the returned `action_taken` and `signal` as a small status line (e.g. "Signal: SELL · Held position" or "Signal: BUY · Bought 76 @ ₹1,307.80").
- The current `last_price` and `last_signal`.

**Trade log panel** (below) — a dense mono table of the portfolio's trades:
columns Date, Side (buy=teal, sell=muted), Quantity, Price, Cash After. Empty
state: "No trades yet — step the portfolio forward to begin."

**Portfolio list** (optional, a sidebar or dropdown) — list existing portfolios
from `/api/paper` so the user can switch between them. Each shows symbol +
value + return. Selecting one loads it into the main panel.

---

## Behaviour

- On page load, fetch `/api/paper` and show existing portfolios (if any). If none, show the create form prominently.
- Creating a portfolio adds it and selects it.
- "Step Forward" is the core interaction — make it satisfying: loading spinner/pulse on the button, then the metrics animate to their new values, and the status line updates.
- Handle errors cleanly (e.g. "No live price available" when markets are closed — the backend returns this in `action_taken`).
- Round money to 2 decimals, mono tabular numbers, green/red for +/- returns.

---

## Deliverable

A Paper Trading page integrated into the existing frontend, reachable via a
Backtest/Paper toggle, matching the existing pure-black + teal terminal design.
Reuse existing components and tokens. Test against the live backend at
NEXT_PUBLIC_API_URL (or localhost:8000 in dev): create a portfolio, step it,
see the trade log update. Show me the result when done.
