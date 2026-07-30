# QuantLab Frontend — Build Brief for Claude Code

You are building the **frontend dashboard** for QuantLab, a quant backtesting & strategy research platform for Indian equities (NSE) and forex. The Python backend (FastAPI) is already built and running. Your job is to build a **premium, Bloomberg-terminal-inspired Next.js dashboard** that talks to it.

**Critical instruction on quality:** This is the visual centerpiece of a portfolio project. It must NOT look AI-generated or templated. Aim for the polish of TradingView, Linear, and Vercel's dashboard. Every spacing, color, and animation choice should feel intentional. A reference mockup (`design-reference.html`) is included in this folder — open it and match its aesthetic closely. When in doubt, favor restraint and craft over decoration.

---

## 1. Tech Stack

- **Next.js 15** (App Router, JavaScript — not TypeScript, to match the rest of the project's simplicity)
- **Tailwind CSS v4** for styling
- **lightweight-charts** (TradingView's library) for the candlestick + equity charts
- **Recharts** as a fallback for the drawdown/simpler charts if needed
- **lucide-react** for icons
- Fonts: **Inter** (UI) + **JetBrains Mono** (all numbers/data) via `next/font/google`

Set it up in a `frontend/` subfolder inside the existing repo (monorepo style). The Python backend stays at the repo root.

---

## 2. Design System (match design-reference.html exactly)

### Color tokens (define as CSS variables in globals.css)
```
--bg-base: #070a10;      /* app background, deepest */
--bg-deep: #0a0e15;      /* gradient partner */
--bg-panel: #0f141d;     /* cards, panels */
--bg-elevated: #141b25;  /* hover, elevated */
--border: #1a2230;       /* default dividers */
--border-hi: #263141;    /* emphasized borders */
--glow-border: #2f4055;  /* hover glow borders */

--text-hi: #eef3f8;      /* headings, key numbers */
--text: #aeb9c7;         /* body */
--text-dim: #616d7e;     /* labels, muted */
--text-faint: #384252;   /* disabled */

--teal: #4fe0cb;         /* PRIMARY — strategy, positive, brand */
--teal-dim: #2a9d8f;     /* teal gradient partner */
--amber: #f5b455;        /* secondary — benchmark, warnings */
--green: #46d160;        /* profit */
--red: #ff5f56;          /* loss */
--blue: #5ca8ff;         /* info */
--purple: #c49bff;       /* validation notes */
```

### Typography rules
- **All numbers, prices, metrics, returns, dates → JetBrains Mono**, with `font-variant-numeric: tabular-nums` (critical — this is the terminal signature)
- UI text, labels, headings → Inter
- Labels: uppercase, `letter-spacing: 1–1.6px`, `font-size: 10-11px`, `font-weight: 600-700`, color `--text-dim`
- Color-code numbers: green for positive returns, red for negative, teal for strategy values

### Visual language
- Deep slate-black background with **faint ambient gradient glows** (teal top-left, purple bottom-right) + a very subtle dot-grid texture
- Panels: `linear-gradient(180deg, var(--bg-panel), var(--bg-deep))`, 1px border, 12px radius, with a subtle top highlight line (`::before` with a faint white gradient)
- Panel titles: uppercase tracked label with a small teal vertical bar accent before it (with glow)
- **Thin borders everywhere, NO drop shadows** (except subtle glows on key accents)
- Corners: 6-12px max (not fully rounded)
- **No emojis in the UI.** Use lucide-react icons or text.

### Animations (subtle, tasteful — not flashy)
- Panels **fade-up** on mount, staggered (0.1s increments)
- The equity chart line **draws itself** on load (stroke-dashoffset animation) — or use lightweight-charts' built-in smooth load
- Run button: subtle **glow pulse** loop
- Metric cards: **hover lift** (translateY -2px) + teal underline appears
- Table rows: subtle background highlight on hover
- Heatmap cells: **scale 1.08** on hover
- Live status dot: **pulse** animation
- Verdict score: circular **progress ring** (arc showing X/4)
- All transitions 0.15-0.2s ease

---

## 3. Layout & Components

### Top command bar (sticky, 56px)
- Left: **logo** — a rounded square (8px) with a teal rising-chart-line SVG + two data-point dots (one teal at the peak, one amber at the low). Next to it "Quant" (white) + "Lab" (teal), then a small `v1.0` mono badge. Add a `filter: drop-shadow` glow to the logo.
- Center: inline "command fields" (terminal style) — SYM selector, STRAT selector, SHORT input, LONG input, then a teal gradient **"Run backtest"** button with a play icon
- Right: live status — pulsing green dot + `490 candles · 2023–24` in mono
- Bottom border with a faint teal gradient line

### Main layout: `grid-template-columns: 1fr 340px`, gap 14px, padding 14px

### Left column (main):
1. **Equity curve panel** — the big chart. Use lightweight-charts. Show the strategy equity curve (teal) and benchmark buy-and-hold (amber, dashed/lighter). Legend top-right. This is the hero element.
2. **Performance panel** — 4 metric cards in a row: Total return, Sharpe, Max drawdown, Alpha. Big mono numbers, color-coded, with a small sub-label.
3. **Versus benchmark panel** — a comparison table (Metric / SMA / Buy&Hold), mono numbers, strategy column in teal.
4. **Parameter sensitivity panel** — the heatmap (short window rows × long window cols), RdYlGn color scale, return % in each cell, "X% profitable" tag.

### Right column (sidebar):
5. **Robustness verdict panel** — a circular progress ring showing the score (e.g. 3/4) in amber, "Mixed evidence / edge unproven" label, then 4 check rows each with a PASS (green) or FAIL (amber) badge + test name + sub-description. Below, a **note box** (purple left-border) with the key insight about parameter vs temporal robustness.

---

## 4. API Integration

The backend runs at `http://localhost:8000`. Use an env var `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`). Create a small `lib/api.js` client.

### Endpoints:

**GET `/api/symbols`** → list of `{ticker, name, exchange, asset_type}`. Populate the SYM selector.

**GET `/api/strategies`** → list of `{key, name, description, parameters: [{key, label, default, min_value, max_value}]}`. Populate the STRAT selector and dynamically render param inputs.

**POST `/api/backtest`** with body:
```json
{ "symbol": "RELIANCE.NS", "strategy": "sma_crossover",
  "params": {"short_window": 20, "long_window": 50},
  "start": "2023-01-01", "end": "2024-12-31", "initial_cash": 100000 }
```
Returns:
```json
{
  "symbol": "...", "strategy": "...", "period": "...", "n_candles": 490,
  "equity_curve": [{"date": "2023-01-02", "equity": 100000}, ...],
  "benchmark_curve": [{"date": "...", "equity": ...}, ...],
  "trades": [{"date": "...", "side": "buy", "quantity": ..., "price": ..., "cost": ...}, ...],
  "metrics": {"total_return_pct", "cagr_pct", "volatility_pct", "sharpe", "sortino",
              "max_drawdown_pct", "max_drawdown_duration_days", "n_days"},
  "comparison": {"alpha_pct", "beats_benchmark", "strategy_return", "benchmark_return",
                 "strategy_sharpe", "benchmark_sharpe", "strategy_max_dd", "benchmark_max_dd"}
}
```
Use `equity_curve` + `benchmark_curve` for the chart, `metrics` for the metric cards, `comparison` for the versus table.

**POST `/api/validate`** with the same body shape. Returns (takes ~5-10s, show a loading state):
```json
{
  "wf_folds": [{"fold_index", "best_params": [s,l], "in_sample_return", "out_of_sample_return"}],
  "wf_avg_in_sample", "wf_avg_out_of_sample", "wf_degradation",
  "mc_n_trades", "mc_median_return", "mc_return_p5", "mc_return_p95", "mc_prob_profit",
  "sens_shorts": [...], "sens_longs": [...], "sens_surface": [[...]], "sens_profitable_pct", "sens_best_params": [s,l],
  "regimes": [{"regime", "strategy_return", "benchmark_return", "n_windows"}],
  "verdict_score", "verdict_walk_forward_ok", "verdict_monte_carlo_ok",
  "verdict_sensitivity_ok", "verdict_regime_ok", "verdict_notes": [...]
}
```
Use `sens_surface` (+ `sens_shorts`/`sens_longs`) for the heatmap, and the `verdict_*` fields for the verdict panel. The `sens_surface` is a 2D grid where `null` = invalid cell; color each cell on a red→yellow→green scale by its return value.

---

## 5. Behaviour

- On load: fetch symbols + strategies, populate selectors with defaults (RELIANCE.NS, sma_crossover, 20/50).
- Clicking "Run backtest": call `/api/backtest`, render chart + metrics + comparison. Then automatically (or via a "Validate" action) call `/api/validate` and render heatmap + verdict. Show tasteful loading states (subtle skeleton pulse, not spinners) — validation is slow.
- Handle errors gracefully (e.g. "No data for symbol") with a clean inline message.
- Round all displayed numbers sensibly (2 decimals for %, tabular mono).
- Fully responsive isn't critical (it's a desktop terminal tool) but it shouldn't break on smaller widths.

---

## 6. Deliverables

1. A working Next.js app in `frontend/` that runs with `npm run dev` on port 3000.
2. Matches the `design-reference.html` aesthetic closely.
3. Connects to the live backend and renders real backtest + validation results.
4. Clean component structure (e.g. `components/CommandBar.jsx`, `EquityChart.jsx`, `MetricsGrid.jsx`, `ComparisonTable.jsx`, `SensitivityHeatmap.jsx`, `VerdictPanel.jsx`).
5. A short `frontend/README.md` explaining how to run it.

Build it step by step, and after scaffolding, confirm the dev server runs before wiring every panel. Prioritise the equity chart and the overall look first — that's the hero.
