"use client";

import { Play, Loader2 } from "lucide-react";
import Dropdown from "./Dropdown";
import StrategyFields from "./StrategyFields";
import ViewToggle from "./ViewToggle";

function Logo() {
  return (
    <div className="logo">
      <svg width="26" height="26" viewBox="0 0 32 32" fill="none">
        <path
          d="M7 6 L22 6 L26 10 L26 24 L11 24 L7 20 Z"
          fill="none"
          stroke="#ffffff"
          strokeWidth="2.4"
          strokeLinejoin="round"
        />
        <path d="M16 16 L23 27" stroke="#f7a03c" strokeWidth="3" strokeLinecap="round" />
      </svg>
      <div className="name">
        QUANT<span>LAB</span>
      </div>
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
  view,
  onViewChange,
}) {
  return (
    <div className="topbar">
      <Logo />

      <ViewToggle view={view} onChange={onViewChange} />

      {view === "backtest" && (
        <>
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
            <StrategyFields
              strategies={strategies}
              strategyKey={strategyKey}
              onStrategyChange={onStrategyChange}
              strategy={strategy}
              params={params}
              onParamChange={onParamChange}
              disabled={loading}
            />
          </div>

          <button className="run-btn" onClick={onRun} disabled={loading}>
            {loading ? <Loader2 size={13} className="animate-spin" /> : <Play size={12} fill="#04120f" />}
            {loading ? "Running…" : "Run backtest"}
          </button>
        </>
      )}

      <div className="spacer" />

      <div className="status">
        <span className={`dot ${statusError ? "error" : ""}`} />
        {statusText}
      </div>
    </div>
  );
}
