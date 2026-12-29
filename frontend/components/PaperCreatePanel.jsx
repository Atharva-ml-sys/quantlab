"use client";

import { Plus, Loader2, TriangleAlert } from "lucide-react";
import StrategyFields from "./StrategyFields";
import SymbolPicker from "./SymbolPicker";
import { isKnownSymbol } from "@/lib/symbols";

export default function PaperCreatePanel({
  symbols,
  symbol,
  onSymbolChange,
  strategies,
  strategyKey,
  onStrategyChange,
  strategy,
  params,
  onParamChange,
  initialCash,
  onInitialCashChange,
  onCreate,
  loading,
  error,
}) {
  return (
    <div className="panel paper-create-panel">
      <div className="panel-head">
        <div className="panel-title">New paper portfolio</div>
        <div className="tag">₹100,000 virtual cash</div>
      </div>
      <div className="panel-body">
        <div className="paper-create-row">
          <SymbolPicker value={symbol} symbols={symbols} onChange={onSymbolChange} disabled={loading} />
          <StrategyFields
            strategies={strategies}
            strategyKey={strategyKey}
            onStrategyChange={onStrategyChange}
            strategy={strategy}
            params={params}
            onParamChange={onParamChange}
            disabled={loading}
          />
          <label className="field cash-field">
            <span className="label">Cash</span>
            <input
              type="number"
              min={1}
              step={1000}
              value={initialCash}
              disabled={loading}
              onChange={(e) => onInitialCashChange(Number(e.target.value))}
            />
          </label>
          <button className="run-btn" onClick={onCreate} disabled={loading}>
            {loading ? <Loader2 size={13} className="animate-spin" /> : <Plus size={12} strokeWidth={3} />}
            {loading ? (isKnownSymbol(symbols, symbol) ? "Creating…" : "Fetching data…") : "Create portfolio"}
          </button>
        </div>
        {error && (
          <div className="run-error" role="alert">
            <TriangleAlert size={14} strokeWidth={2.5} />
            <span>{error}</span>
          </div>
        )}
      </div>
    </div>
  );
}
