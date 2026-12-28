"use client";

import { fmtCurrency, fmtPct, signClass } from "@/lib/format";
import { strategyName } from "@/lib/useStrategySelection";

export default function PaperPortfolioList({ portfolios, strategies, selectedId, onSelect }) {
  return (
    <div className="panel" style={{ flex: 1 }}>
      <div className="panel-head">
        <div className="panel-title">Portfolios</div>
        <div className="tag">{portfolios.length}</div>
      </div>
      {portfolios.length === 0 ? (
        <div className="text-text-dim text-[12px] py-6 px-[18px] text-center">
          No portfolios yet.
        </div>
      ) : (
        <div className="paper-portfolio-list">
          {portfolios.map((p) => (
            <button
              key={p.id}
              type="button"
              className={`paper-portfolio-item ${p.id === selectedId ? "active" : ""}`}
              onClick={() => onSelect(p.id)}
            >
              <div className="paper-portfolio-item-top">
                <span className="mono paper-portfolio-item-symbol">{p.symbol}</span>
                <span className={`mono ${signClass(p.total_return_pct)}`}>{fmtPct(p.total_return_pct)}</span>
              </div>
              <div className="paper-portfolio-item-bottom">
                <span>{strategyName(strategies, p.strategy)}</span>
                <span className="mono">{fmtCurrency(p.portfolio_value, 0)}</span>
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
