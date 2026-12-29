"use client";

import { Zap, Loader2 } from "lucide-react";
import CountUp from "./CountUp";
import { fmtCurrency, fmtPct, signClass } from "@/lib/format";
import { strategyName } from "@/lib/useStrategySelection";

const fmtMoney = (value) => fmtCurrency(value, 2);

function Metric({ label, value, valueClass = "", sub }) {
  return (
    <div className="metric">
      <div className="m-label">{label}</div>
      <div className={`m-value ${valueClass}`}>{value}</div>
      <div className="m-sub">{sub}</div>
    </div>
  );
}

export default function PaperPortfolioPanel({ portfolio, strategies, onStep, stepLoading, stepStatus }) {
  if (!portfolio) return null;

  const {
    id,
    symbol,
    strategy,
    params,
    initial_cash,
    portfolio_value,
    total_return_pct,
    cash,
    quantity,
    avg_price,
    last_price,
    last_signal,
  } = portfolio;

  return (
    <div className="panel p2 paper-detail">
      <div className="panel-head">
        <div className="panel-title">
          Portfolio
          <span className="accent">/ {symbol}</span>
        </div>
        <div className="paper-header-right">
          <span className={`dot ${last_price ? "" : "error"}`} />
          <span className="tag">
            {strategyName(strategies, strategy)}
            {params && Object.keys(params).length > 0 && ` · ${Object.values(params).join("/")}`}
          </span>
        </div>
      </div>

      <div className="paper-metrics">
        {/* Keyed so the numbers count up again when another portfolio is picked. */}
        <div className="metrics-grid" key={id}>
          <Metric
            label="Portfolio value"
            value={<CountUp value={portfolio_value} format={fmtMoney} />}
            sub={`Started with ${fmtCurrency(initial_cash)}`}
          />
          <Metric
            label="Total return"
            value={<CountUp value={total_return_pct} format={fmtPct} />}
            valueClass={signClass(total_return_pct)}
            sub="since creation"
          />
          <Metric
            label="Cash"
            value={<CountUp value={cash} format={fmtMoney} />}
            sub="available to trade"
          />
          <Metric
            label="Position"
            value={quantity ? quantity.toFixed(0) : "—"}
            sub={quantity ? `shares @ ${fmtMoney(avg_price)}` : "no open position"}
          />
        </div>
      </div>

      <div className="panel-body paper-step-body">
        <div className="paper-price">
          <div className="paper-price-label">Last price</div>
          <div className="paper-price-row">
            <span className="mono paper-last-price">{last_price ? fmtMoney(last_price) : "—"}</span>
            {last_signal && (
              <span className={`tag ${last_signal === "buy" ? "good" : last_signal === "sell" ? "bad" : ""}`}>
                last signal: {last_signal}
              </span>
            )}
          </div>
        </div>

        <button className="run-btn paper-step-btn" onClick={onStep} disabled={stepLoading}>
          {stepLoading ? <Loader2 size={13} className="animate-spin" /> : <Zap size={12} fill="#04120f" />}
          {stepLoading ? "Fetching live price…" : "Step forward"}
        </button>

        {stepStatus && (
          <div role="status" className={`paper-status-line ${stepStatus.error ? "neg" : ""}`}>{stepStatus.text}</div>
        )}
      </div>
    </div>
  );
}
