# QuantLab

**A quantitative backtesting and strategy-research platform for Indian equities (NSE) and forex — with a validation suite that tells you whether a strategy's edge is real or just overfit, plus live paper trading to forward-test it.**

**Live demo → [quantlab-lyart.vercel.app](https://quantlab-lyart.vercel.app)**

> *Note: the backend runs on a free tier and spins down after inactivity — the first request after an idle period may take ~20–40s to wake the server, then runs at normal speed.*

![QuantLab dashboard](docs/dashboard.png)

---

## What it is

Most retail backtesting tools happily report that a strategy returned +29% and leave it there. That number is often a mirage — a strategy tuned until it fit one slice of history perfectly, with no edge on anything it hasn't already seen.

QuantLab exists to answer the harder question: **skill, or luck?** It runs event-driven backtests with realistic Indian trading costs, then subjects every result to a four-test validation suite designed to expose overfitting. A strategy that looks great on a single backtest but collapses out-of-sample gets flagged — because that's the difference between a real edge and a coincidence. And once you've backtested a strategy, you can **paper-trade it forward** on live prices to see whether the edge survives on data it has never seen.

It's an interactive research tool: pick a symbol, a strategy, and its parameters, run a backtest, and explore the equity curve, risk-adjusted metrics, a benchmark comparison, a parameter-sensitivity heatmap, and a combined robustness verdict — all in the browser.

---

## Key features

**Event-driven backtest engine** — Fills at the *next* candle's open, making look-ahead bias structurally impossible rather than something to remember to avoid. Includes a full Indian equity cost model (STT, exchange and SEBI charges, stamp duty, GST, slippage).

**Performance analytics** — CAGR, Sharpe, Sortino, volatility, and drawdown (depth *and* duration), plus trade-level stats (win rate, profit factor, exposure) and a fair benchmark comparison that runs buy-and-hold through the same engine and costs.

**Validation suite (the core differentiator)** — Four independent tests, each attacking a result from a different angle:
- **Walk-forward analysis** — optimises parameters on one window, tests them on the next *unseen* window, and measures the degradation. Catches temporal overfitting.
- **Monte Carlo** — reshuffles trade returns thousands of times to see how much the outcome depended on lucky ordering.
- **Parameter sensitivity** — sweeps a grid of parameters to distinguish a broad profitable plateau (robust) from an isolated lucky spike (overfit).
- **Regime analysis** — splits history into bull / bear / sideways periods to check the strategy survives all market conditions.

These roll up into a single robustness verdict — and, crucially, it flags when the tests *disagree*. Parameter-robustness and temporal-robustness are different things, and a good suite surfaces that distinction instead of averaging it away.

**Live paper trading** — Forward-test a strategy on live prices with virtual money. Create a paper portfolio, then step it forward: each step fetches the current price, computes the signal, and buys, sells, or holds against a persistent virtual portfolio — through the same cost model the backtest uses. Portfolios and their trade logs persist across sessions. Where the backtest replays history, paper trading is the honest sequel: the strategy meets data it has never seen.

**Interactive dashboard** — A dense, institutional-terminal-style UI (TradingView charts, live equity curve vs benchmark, metrics, heatmap, and verdict) that recomputes everything for whatever symbol, strategy, and parameters you choose.

![QuantLab paper trading](docs/paper-trading.png)

---

## Tech stack

| Layer | Tools |
|---|---|
| **Backend** | Python 3.13, FastAPI, pandas, NumPy, SQLAlchemy |
| **Data** | yfinance, Supabase (PostgreSQL) |
| **Frontend** | Next.js 15, Tailwind CSS v4, lightweight-charts (TradingView) |
| **Charts / analytics** | matplotlib, mplfinance |
| **Deployment** | Render (backend), Vercel (frontend), Supabase (database) |

---

## Architecture

```
Vercel (Next.js frontend)
        │  HTTPS
        ▼
Render (FastAPI backend)
        │  engine · analytics · validation · paper trading
        ▼
Supabase (PostgreSQL — candles, symbols, paper portfolios & trades)
```

The API is a thin layer over a tested library: endpoints validate input, call the engine/analytics/validation modules, and serialise their results to JSON. No trading or analytics logic lives in the web layer — which is why the same code that runs the CLI backtests powers the dashboard unchanged.

---

## Project structure

```
quantlab/
├── quantlab/
│   ├── data/          # fetch, load, read, quality-check market data
│   ├── engine/        # event-driven backtest engine + cost model
│   ├── strategies/    # SMA crossover, buy-and-hold
│   ├── analytics/     # metrics, trade stats, benchmark, tearsheet
│   ├── validation/    # walk-forward, Monte Carlo, sensitivity, regimes, verdict
│   ├── paper/         # live paper trading engine + persistence
│   └── api/           # FastAPI app, schemas, strategy factory
├── frontend/          # Next.js dashboard
├── scripts/           # data loading + test harnesses
└── render.yaml        # backend deploy config
```

---

## Running locally

**Prerequisites:** Python 3.13, Node.js 18+, and a Supabase project (for the market-data and paper-trading tables).

**Backend**
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env   # then fill in the values
uvicorn quantlab.api.main:app --reload --port 8000
```
API docs are then served at `http://localhost:8000/docs`.

**Frontend**
```bash
cd frontend
npm install
# set NEXT_PUBLIC_API_URL=http://localhost:8000, NEXT_PUBLIC_SUPABASE_URL and
# NEXT_PUBLIC_SUPABASE_ANON_KEY (the publishable key) in .env.local
npm run dev
```
Dashboard runs at `http://localhost:3000`.

**Loading data**
```bash
python scripts/load_symbols.py    # loads a set of liquid NSE large-caps
```

**Refreshing data daily**

`POST /api/admin/refresh-data` adds the latest candles for every stored symbol. It's meant for a cron job: set `REFRESH_SECRET` on the backend and send the same value in the `X-Refresh-Secret` header. Without `REFRESH_SECRET` the endpoint is disabled (503).

**Rate limits and caching**

Each client IP gets a per-minute allowance for each endpoint; going over it returns a 429. The limits are constants in `quantlab/api/limits.py`:

| Endpoints | Limit |
|---|---|
| `/api/backtest`, `/api/validate` | 10/minute |
| `/api/paper/*` | 30/minute |
| `/api/symbols`, `/api/strategies` | 60/minute |
| `/`, `/api/admin/refresh-data` | none |

`/api/symbols` is cached for 60 seconds (`SYMBOLS_CACHE_SECONDS` in `quantlab/api/main.py`), or until a new symbol is fetched. Nothing else is cached. Counts and cache live in memory, so they assume a single server instance.

---

## Design notes

**Why is login only for paper trading?** Backtesting and validation have no per-user state, so there's nothing to log in for: anyone can test any symbol and strategy. Paper portfolios belong to someone, so they need an account. Supabase Auth handles login, and the API verifies each token and returns only that user's portfolios.

**Why the honesty?** The whole point of the project is that a single backtest is not evidence of edge. A tool that only ever shows the headline return is quietly encouraging overfitting. QuantLab is built to do the opposite — to make the failure modes visible, and to let you forward-test on live data rather than trusting history alone.

---

## Example finding

Running an SMA 20/50 crossover on RELIANCE (2023–24) produces a headline **+29% return** — but walk-forward analysis shows that in-sample performance (+18.9%) collapses to **−1.8% out-of-sample**, a 20.7pp degradation. The sensitivity heatmap, meanwhile, shows a broad profitable plateau. The verdict: **3/4 tests pass, edge unproven** — the parameters are robust *within* this period but not *across* time. Exactly the kind of nuance a single number hides.

---

*Built as a portfolio project exploring quantitative finance, honest strategy evaluation, and full-stack engineering.*
