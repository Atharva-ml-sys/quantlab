"use client";

import Image from "next/image";
import Link from "next/link";
import { Play, Loader2 } from "lucide-react";
import StrategyFields from "./StrategyFields";
import SymbolPicker from "./SymbolPicker";
import { isKnownSymbol } from "@/lib/symbols";
import ViewToggle from "./ViewToggle";
import { useAuth } from "./AuthProvider";

function Logo() {
  return (
    <Link href="/" className="logo" aria-label="QuantLab home">
      <Image
        src="/logo-mark.png"
        alt=""
        width={30}
        height={30}
        className="shrink-0"
        loading="eager"
        unoptimized
      />
      <div className="name">
        QUANT<span>LAB</span>
      </div>
    </Link>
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
    <div className="topbar bt-bar">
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
