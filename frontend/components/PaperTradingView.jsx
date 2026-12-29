"use client";

import { useCallback, useEffect, useState } from "react";
import { ChartSpline, TriangleAlert } from "lucide-react";
import PaperCreatePanel from "./PaperCreatePanel";
import PaperPortfolioPanel from "./PaperPortfolioPanel";
import PaperTradeLog from "./PaperTradeLog";
import PaperPortfolioList from "./PaperPortfolioList";
import { useAuth } from "./AuthProvider";
import {
  createPaperPortfolio,
  listPaperPortfolios,
  stepPaperPortfolio,
  ApiError,
} from "@/lib/api";
import { useStrategySelection } from "@/lib/useStrategySelection";

const DEFAULT_SYMBOL = "RELIANCE.NS";

export default function PaperTradingView({ symbols, strategies, onSymbolsChanged }) {
  const { expireSession } = useAuth();
  const [portfolios, setPortfolios] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [bootLoading, setBootLoading] = useState(true);
  const [bootError, setBootError] = useState(null);

  const [symbol, setSymbol] = useState(DEFAULT_SYMBOL);
  const { strategyKey, strategy, params, changeStrategy, changeParam } =
    useStrategySelection(strategies);
  const [initialCash, setInitialCash] = useState(100000);
  const [createLoading, setCreateLoading] = useState(false);
  const [createError, setCreateError] = useState(null);

  const [stepLoading, setStepLoading] = useState(false);
  const [stepStatus, setStepStatus] = useState(null);
  const [notice, setNotice] = useState(null);

  useEffect(() => {
    listPaperPortfolios()
      .then((data) => {
        setPortfolios(data);
        if (data.length > 0) setSelectedId(data[0].id);
      })
      .catch((e) => {
        // Not logged in as far as the backend is concerned: back to the login form.
        if (e.status === 401) expireSession();
        else setBootError(e instanceof ApiError ? e.message : "Failed to load portfolios.");
      })
      .finally(() => setBootLoading(false));
  }, [expireSession]);

  const handleCreate = useCallback(async () => {
    setCreateLoading(true);
    setCreateError(null);
    setNotice(null);
    try {
      const portfolio = await createPaperPortfolio({
        symbol,
        strategy: strategyKey,
        params,
        initial_cash: initialCash,
      });
      setPortfolios((prev) => [portfolio, ...prev]);
      setSelectedId(portfolio.id);
      setStepStatus(null);
      // Creating a portfolio fetches an unknown symbol: show it in the lists.
      if (!symbols.some((s) => s.ticker === symbol)) onSymbolsChanged?.();
    } catch (e) {
      if (e.status === 401) expireSession();
      else setCreateError(e instanceof ApiError ? e.message : "Failed to create portfolio.");
    } finally {
      setCreateLoading(false);
    }
  }, [symbol, symbols, strategyKey, params, initialCash, onSymbolsChanged, expireSession]);

  const handleStep = useCallback(async () => {
    if (!selectedId) return;
    setStepLoading(true);
    setNotice(null);
    try {
      const res = await stepPaperPortfolio(selectedId);
      setPortfolios((prev) => prev.map((p) => (p.id === res.portfolio.id ? res.portfolio : p)));
      setStepStatus({
        text: `Signal: ${res.signal.toUpperCase()} · ${res.action_taken}`,
        error: res.action_taken === "No live price available",
      });
    } catch (e) {
      if (e.status === 401) {
        expireSession();
      } else if (e.status === 404) {
        // Deleted, or not this user's: drop it and show the next one, if any.
        const remaining = portfolios.filter((p) => p.id !== selectedId);
        setPortfolios(remaining);
        setSelectedId(remaining[0]?.id ?? null);
        setStepStatus(null);
        setNotice("That portfolio is no longer available, so it was removed from your list.");
      } else {
        setStepStatus({
          text: e instanceof ApiError ? e.message : "Step failed.",
          error: true,
        });
      }
    } finally {
      setStepLoading(false);
    }
  }, [selectedId, portfolios, expireSession]);

  const handleSelect = useCallback((id) => {
    setSelectedId(id);
    setStepStatus(null);
    setNotice(null);
  }, []);

  const selectedPortfolio = portfolios.find((p) => p.id === selectedId) || null;

  return (
    <div className="layout">
      <div className="main-col">
        <PaperCreatePanel
          symbols={symbols}
          symbol={symbol}
          onSymbolChange={setSymbol}
          strategies={strategies}
          strategyKey={strategyKey}
          onStrategyChange={changeStrategy}
          strategy={strategy}
          params={params}
          onParamChange={changeParam}
          initialCash={initialCash}
          onInitialCashChange={setInitialCash}
          onCreate={handleCreate}
          loading={createLoading}
          error={createError}
        />

        {notice && <div className="auth-message paper-notice" role="status">{notice}</div>}

        {bootLoading ? (
          <div className="panel p2 paper-detail" role="status" aria-label="Loading portfolios">
            <div className="panel-head">
              <div className="panel-title">Loading portfolios…</div>
            </div>
            <div className="paper-metrics">
              <div className="metrics-grid">
                {[1, 2, 3, 4].map((i) => (
                  <div className="metric" key={i}>
                    <div className="skeleton h-[14px] w-20 max-w-full mb-[14px]" />
                    <div className="skeleton h-[28px] w-32 max-w-full" />
                    <div className="skeleton h-[12px] w-16 mt-[12px]" />
                  </div>
                ))}
              </div>
            </div>
          </div>
        ) : bootError ? (
          <div className="run-error paper-detail" role="alert">
            <TriangleAlert size={14} strokeWidth={2.5} />
            <span>{bootError}</span>
          </div>
        ) : selectedPortfolio ? (
          <>
            <PaperPortfolioPanel
              portfolio={selectedPortfolio}
              strategies={strategies}
              onStep={handleStep}
              stepLoading={stepLoading}
              stepStatus={stepStatus}
            />
            <PaperTradeLog trades={selectedPortfolio.trades} />
          </>
        ) : (
          <div className="panel p2 paper-detail">
            <div className="paper-empty">
              <div className="paper-empty-icon"><ChartSpline size={20} strokeWidth={1.75} /></div>
              <div className="paper-empty-title">No paper portfolios yet</div>
              Create one above to start forward-testing.
            </div>
          </div>
        )}
      </div>
      <div className="side-col">
        <PaperPortfolioList
          portfolios={portfolios}
          strategies={strategies}
          selectedId={selectedId}
          onSelect={handleSelect}
          loading={bootLoading}
        />
      </div>
    </div>
  );
}
