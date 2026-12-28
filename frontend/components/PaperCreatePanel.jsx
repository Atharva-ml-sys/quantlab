"use client";

import { Plus, Loader2 } from "lucide-react";
import Dropdown from "./Dropdown";

export default function PaperCreatePanel({
  symbols,
  symbol,
  onSymbolChange,
  shortWindow,
  longWindow,
  onShortWindowChange,
  onLongWindowChange,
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
          <Dropdown
            label="SYM"
            value={symbol}
            options={symbols}
            onChange={onSymbolChange}
            getKey={(o) => o.ticker}
            getLabel={(o) => o.ticker}
            disabled={loading}
          />
          <label className="field">
            <span className="label">Strategy</span>
            <span className="mono text-text-hi">SMA Crossover</span>
          </label>
          <label className="field">
            <span className="label">Short</span>
            <input
              type="number"
              min={2}
              max={100}
              value={shortWindow}
              disabled={loading}
              onChange={(e) => onShortWindowChange(Number(e.target.value))}
            />
          </label>
          <label className="field">
            <span className="label">Long</span>
            <input
              type="number"
              min={5}
              max={250}
              value={longWindow}
              disabled={loading}
              onChange={(e) => onLongWindowChange(Number(e.target.value))}
            />
          </label>
          <label className="field">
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
            {loading ? "Creating…" : "Create portfolio"}
          </button>
        </div>
        {error && <div className="paper-create-error">{error}</div>}
      </div>
    </div>
  );
}
