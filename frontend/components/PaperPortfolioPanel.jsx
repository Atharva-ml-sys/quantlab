"use client";

import { Zap, Loader2 } from "lucide-react";
import { fmtCurrency, fmtPct, signClass } from "@/lib/format";
import { strategyName } from "@/lib/useStrategySelection";

function PositionValue({ quantity, avgPrice }) {
  if (!quantity) return "—";
  return `${quantity.toFixed(0)} @ ${fmtCurrency(avgPrice, 2)}`;
}

export default function PaperPortfolioPanel({ portfolio, strategies, onStep, stepLoading, stepStatus }) {
  if (!portfolio) return null;

  const {
    symbol,
    strategy,
    params,
    portfolio_value,
    total_return_pct,
    cash,
    quantity,
    avg_price,
    last_price,
    last_signal,
  } = portfolio;

  return (
    <div className="panel">
      <div className="panel-head">
        <div className="panel-title">
          Portfolio
          <span className="accent">{symbol}</span>
        </div>
        <div className="paper-header-right">
          <span className={`dot ${last_price ? "" : "error"}`} />
          <span className="tag">
            {strategyName(strategies, strategy)}
            {params && Object.keys(params).length > 0 && ` · ${Object.values(params).join("/")}`}
          </span>
        </div>
      </div>

      <div className="metrics-grid">
        <div className="metric">
          <div className="m-label">Portfolio value</div>
          <div className="m-value">{fmtCurrency(portfolio_value, 2)}</div>
        </div>
        <div className="metric">
          <div className="m-label">Total return</div>
          <div className={`m-value ${signClass(total_return_pct)}`}>{fmtPct(total_return_pct)}</div>
        </div>
        <div className="metric">
          <div className="m-label">Cash</div>
          <div className="m-value">{fmtCurrency(cash, 2)}</div>
        </div>
        <div className="metric">
          <div className="m-label">Position</div>
          <div className="m-value paper-position-value">
            <PositionValue quantity={quantity} avgPrice={avg_price} />
          </div>
        </div>
      </div>

      <div className="panel-body paper-step-body">
        <div className="paper-price-row">
          <span className="mono text-text-hi paper-last-price">
            {last_price ? fmtCurrency(last_price, 2) : "—"}
          </span>
          {last_signal && (
            <span className={`tag ${last_signal === "buy" ? "good" : last_signal === "sell" ? "bad" : ""}`}>
              last signal: {last_signal}
            </span>
          )}
        </div>

        <button className="run-btn paper-step-btn" onClick={onStep} disabled={stepLoading}>
          {stepLoading ? <Loader2 size={13} className="animate-spin" /> : <Zap size={12} fill="#04120f" />}
          {stepLoading ? "Fetching live price…" : "Step forward"}
        </button>

        {stepStatus && (
          <div className={`paper-status-line ${stepStatus.error ? "neg" : ""}`}>{stepStatus.text}</div>
        )}
      </div>
    </div>
  );
}
