"use client";

import { Layers } from "lucide-react";
import { fmtCurrency, fmtPct, signClass } from "@/lib/format";
import { strategyName } from "@/lib/useStrategySelection";

export default function PaperPortfolioList({ portfolios, strategies, selectedId, onSelect, loading }) {
  return (
    <div className="panel p5 paper-list-panel">
      <div className="panel-head">
        <div className="panel-title">Portfolios</div>
        {!loading && <div className="tag">{portfolios.length}</div>}
      </div>
      {loading ? (
        <div className="paper-portfolio-list">
          {[1, 2, 3].map((i) => (
            <div key={i} className="skeleton h-[66px] w-full shrink-0" />
          ))}
        </div>
      ) : portfolios.length === 0 ? (
        <div className="paper-empty compact">
          <div className="paper-empty-icon"><Layers size={20} strokeWidth={1.75} /></div>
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
