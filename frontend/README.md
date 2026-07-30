# QuantLab Frontend

A Bloomberg-terminal-inspired dashboard for the QuantLab backtesting engine. Built with Next.js 15 (App Router), Tailwind CSS v4, and TradingView's `lightweight-charts`.

## Running it

1. Make sure the FastAPI backend is running at `http://localhost:8000` (from the repo root, e.g. `uvicorn quantlab.api.main:app --reload`).
2. Install dependencies and start the dev server:

```bash
cd frontend
npm install
npm run dev
```

3. Open [http://localhost:3000](http://localhost:3000).

The backend URL is configured via `NEXT_PUBLIC_API_URL` in `.env.local` (defaults to `http://localhost:8000`).

## Using the dashboard

1. Pick a symbol and strategy in the top command bar, adjust parameters (e.g. SHORT/LONG windows for SMA Crossover), and click **Run backtest**.
2. The equity curve, performance metrics, and versus-benchmark table render immediately.
3. A robustness validation run (walk-forward, Monte Carlo, parameter sensitivity, regime analysis) kicks off automatically in the background — the sensitivity heatmap and robustness verdict panels populate with skeleton loaders while it runs (this can take several seconds).

Note: `/api/validate` currently only supports the `sma_crossover` strategy on the backend — running it against other strategies (e.g. Buy & Hold) will show a clean inline "not supported" message in those two panels instead of failing silently.

## Project structure

```
app/
  layout.js          Root layout, fonts (Inter + JetBrains Mono)
  page.js             Main dashboard page — owns all state and API calls
  globals.css          Design tokens + component-level styles
components/
  CommandBar.jsx        Top bar: symbol/strategy selectors, param inputs, run button
  Dropdown.jsx          Reusable custom dropdown used by CommandBar
  EquityChart.jsx        Hero chart panel (lightweight-charts)
  MetricsGrid.jsx        4-up performance metric cards
  ComparisonTable.jsx     Strategy vs. benchmark table
  SensitivityHeatmap.jsx   Parameter sensitivity return surface
  VerdictPanel.jsx        Robustness verdict ring + checklist
lib/
  api.js               Fetch client for the FastAPI backend
  format.js             Number/date formatting helpers
```

## Tech stack

- Next.js 15 (App Router, JavaScript)
- Tailwind CSS v4
- `lightweight-charts` for the equity curve
- `lucide-react` for icons
- Inter + JetBrains Mono via `next/font/google`
