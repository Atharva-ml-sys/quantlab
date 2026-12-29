"use client";

import { Play, Loader2 } from "lucide-react";
import StrategyFields from "./StrategyFields";
import SymbolPicker from "./SymbolPicker";
import { isKnownSymbol } from "@/lib/symbols";
import ViewToggle from "./ViewToggle";
import { useAuth } from "./AuthProvider";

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
  const { user, logout } = useAuth();

  return (
    <div className={`topbar ${view === "backtest" ? "bt-bar" : ""}`}>
      <Logo />

      <ViewToggle view={view} onChange={onViewChange} />

      {view === "backtest" && (
        <>
          <div className="cmd-group">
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
          </div>

          <button className="run-btn" onClick={onRun} disabled={loading}>
            {loading ? <Loader2 size={13} className="animate-spin" /> : <Play size={12} fill="#04120f" />}
            {loading ? (isKnownSymbol(symbols, symbol) ? "Running…" : "Fetching data…") : "Run backtest"}
          </button>
        </>
      )}

      <div className="spacer" />

      <div className="status">
        <span className={`dot ${statusError ? "error" : ""}`} />
        <span className="status-text" title={statusText}>{statusText}</span>
      </div>

      {user && (
        <div className="user-menu">
          <span className="user-email" title={user.email}>{user.email}</span>
          <button type="button" className="view-toggle-item" onClick={logout}>
            Log out
          </button>
        </div>
      )}
    </div>
  );
}
