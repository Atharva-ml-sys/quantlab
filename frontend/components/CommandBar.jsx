"use client";

import { Play, Loader2 } from "lucide-react";
import Dropdown from "./Dropdown";

function Logo() {
  return (
    <div className="logo">
      <svg width="20" height="20" viewBox="0 0 32 32" fill="none">
        <rect x="1" y="1" width="30" height="30" rx="4" fill="#0c0e13" stroke="#4fe0cb" strokeWidth="1.5" />
        <path
          d="M9 20 L13 12 L17 17 L23 9"
          stroke="#4fe0cb"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />
        <circle cx="23" cy="9" r="2.2" fill="#4fe0cb" />
        <circle cx="9" cy="20" r="1.6" fill="#f5b455" />
      </svg>
      <div className="name">
        Quant<span>Lab</span>
      </div>
      <span className="badge">v1.0</span>
    </div>
  );
}

export default function CommandBar({
  symbols,
  strategies,
  symbol,
  onSymbolChange,
  strategyKey,
  onStrategyChange,
  strategy,
  params,
  onParamChange,
  onRun,
  loading,
  statusText,
  statusError,
}) {
  return (
    <div className="topbar">
      <Logo />

      <div className="cmd-group">
        <Dropdown
          label="SYM"
          value={symbol}
          options={symbols}
          onChange={onSymbolChange}
          getKey={(o) => o.ticker}
          getLabel={(o) => o.ticker}
          disabled={loading}
        />
        <Dropdown
          label="STRAT"
          value={strategyKey}
          options={strategies}
          onChange={onStrategyChange}
          getKey={(o) => o.key}
          getLabel={(o) => o.name}
          disabled={loading}
        />
        {strategy?.parameters?.map((p) => (
          <label className="field" key={p.key}>
            <span className="label">{p.label.split(" ")[0]}</span>
            <input
              type="number"
              min={p.min_value}
              max={p.max_value}
              value={params[p.key] ?? p.default}
              disabled={loading}
              onChange={(e) => onParamChange(p.key, Number(e.target.value))}
            />
          </label>
        ))}
        <button className="run-btn" onClick={onRun} disabled={loading}>
          {loading ? <Loader2 size={13} className="animate-spin" /> : <Play size={12} fill="#06120f" />}
          {loading ? "Running…" : "Run backtest"}
        </button>
      </div>

      <div className="spacer" />

      <div className="status">
        <span className={`dot ${statusError ? "error" : ""}`} />
        {statusText}
      </div>
    </div>
  );
}
