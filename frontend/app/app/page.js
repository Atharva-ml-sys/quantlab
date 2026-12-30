"use client";

import { useEffect, useRef, useState, useCallback } from "react";
import { Loader2 } from "lucide-react";
import CommandBar from "@/components/CommandBar";
import ExportMenu from "@/components/ExportMenu";
import EquityChart from "@/components/EquityChart";
import MetricsGrid from "@/components/MetricsGrid";
import ComparisonTable from "@/components/ComparisonTable";
import SensitivityHeatmap from "@/components/SensitivityHeatmap";
import VerdictPanel from "@/components/VerdictPanel";
import PaperTradingView from "@/components/PaperTradingView";
import AuthForm from "@/components/AuthForm";
import { useAuth } from "@/components/AuthProvider";
import { getSymbols, getStrategies, runBacktest, runValidation, ApiError } from "@/lib/api";
import { fmtDateRange } from "@/lib/format";
import { useStrategySelection } from "@/lib/useStrategySelection";
import { isKnownSymbol } from "@/lib/symbols";
import "../backtest.css";
import "../paper.css";

const DEFAULT_SYMBOL = "RELIANCE.NS";
const DEFAULT_STRATEGY = "sma_crossover";

export default function Home() {
  const { user, ready } = useAuth();
  const [view, setView] = useState("backtest");
  const [symbols, setSymbols] = useState([]);
  const [strategies, setStrategies] = useState([]);
  const [symbol, setSymbol] = useState(DEFAULT_SYMBOL);
  const { strategyKey, strategy, params, changeStrategy, changeParam } =
    useStrategySelection(strategies, DEFAULT_STRATEGY);

  const [bootError, setBootError] = useState(null);
  const [backtestLoading, setBacktestLoading] = useState(false);
  const [backtestError, setBacktestError] = useState(null);
  const [result, setResult] = useState(null);

  const [validationLoading, setValidationLoading] = useState(false);
  const [validationError, setValidationError] = useState(null);
  const [validation, setValidation] = useState(null);
  const latestRun = useRef(0);

  useEffect(() => {
    Promise.all([getSymbols(), getStrategies()])
      .then(([syms, strats]) => {
        setSymbols(syms);
        setStrategies(strats);
      })
      .catch((e) => setBootError(e instanceof ApiError ? e.message : "Failed to load."));
  }, []);

  // Re-read /api/symbols, e.g. after a run fetched a new symbol on demand.
  // Best effort: a failure here just leaves the current list in place.
  const refreshSymbols = useCallback(() => {
    getSymbols().then(setSymbols).catch(() => {});
  }, []);

  const handleRun = useCallback(async () => {
    // Validation is slow and a new run can start meanwhile; a superseded run's
    // verdict must not land next to the newer run's numbers.
    const runId = ++latestRun.current;
    const isLatest = () => runId === latestRun.current;

    setBacktestLoading(true);
    setBacktestError(null);
    setValidation(null);
    setValidationError(null);
    setValidationLoading(false);

    const payload = {
      symbol,
      strategy: strategyKey,
      params,
      // No start/end: the backend treats missing dates as "full history".
      initial_cash: 100000,
    };

    let backtestOk = false;
    try {
      const data = await runBacktest(payload);
      // Keep what was actually run: the form can change before an export.
      setResult({
        ...data,
        run: {
          strategyName: strategy?.name || strategyKey,
          params: (strategy?.parameters || []).map((p) => ({ label: p.label, value: params[p.key] })),
          initialCash: payload.initial_cash,
        },
      });
      backtestOk = true;
      // A symbol fetched on demand is now stored: refresh the list so it shows.
      if (!isKnownSymbol(symbols, symbol)) refreshSymbols();
    } catch (e) {
      setBacktestError(e instanceof ApiError ? e.message : "Backtest failed.");
      setResult(null);
    } finally {
      setBacktestLoading(false);
    }

    if (!backtestOk) return;

    setValidationLoading(true);
    try {
      const data = await runValidation(payload);
      if (isLatest()) setValidation(data);
    } catch (e) {
      if (isLatest()) setValidationError(e instanceof ApiError ? e.message : "Validation failed.");
    } finally {
      if (isLatest()) setValidationLoading(false);
    }
  }, [symbol, symbols, strategyKey, strategy, params, refreshSymbols]);

  const statusText = bootError
    ? bootError
    : backtestLoading && !isKnownSymbol(symbols, symbol)
    ? `fetching ${symbol} history…`
    : backtestError
    ? "backtest failed"
    : result
    ? `${result.n_candles} candles · ${fmtDateRange(result.equity_curve[0]?.date, result.equity_curve.at(-1)?.date)}`
    : `${symbols.length ? symbols.length + " symbols loaded" : "connecting…"}`;

  return (
    <>
      <CommandBar
        symbols={symbols}
        strategies={strategies}
        symbol={symbol}
        onSymbolChange={setSymbol}
        strategyKey={strategyKey}
        onStrategyChange={changeStrategy}
        strategy={strategy}
        params={params}
        onParamChange={changeParam}
        onRun={handleRun}
        loading={backtestLoading}
        statusText={statusText}
        statusError={!!bootError || !!backtestError}
        view={view}
        onViewChange={setView}
      />

      {view === "backtest" ? (
        <div className="bt">
          <div className="layout">
            <div className="main-col">
              <EquityChart
                symbol={result?.symbol || symbol}
                strategyLabel={strategy?.name}
                equityCurve={result?.equity_curve}
                benchmarkCurve={result?.benchmark_curve}
                trades={result?.trades}
                loading={backtestLoading}
                error={backtestError}
                actions={
                  <ExportMenu
                    result={backtestLoading ? null : result}
                    validation={validation}
                    validationLoading={validationLoading}
                    validationError={validationError}
                  />
                }
              />
              <MetricsGrid metrics={result?.metrics} comparison={result?.comparison} loading={backtestLoading} />
              <ComparisonTable
                comparison={result?.comparison}
                strategyLabel={strategy?.name}
                trades={result?.trades}
                equityCurve={result?.equity_curve}
                loading={backtestLoading}
              />
              <SensitivityHeatmap validation={validation} loading={validationLoading} error={validationError} />
            </div>
            <div className="side-col">
              <VerdictPanel validation={validation} loading={validationLoading} error={validationError} />
            </div>
          </div>

          <div className="footnote">QuantLab · &ldquo;Skill, or luck? Let&apos;s find out.&rdquo;</div>
        </div>
      ) : (
        <div className="bt pt">
          {!ready ? (
            <div className="pt-checking" role="status">
              <div className="loading-pill">
                <Loader2 size={14} className="animate-spin" />
                Checking login
              </div>
            </div>
          ) : user ? (
            // Keyed by user so one account's portfolios never show under another.
            <PaperTradingView
              key={user.id}
              symbols={symbols}
              strategies={strategies}
              onSymbolsChanged={refreshSymbols}
            />
          ) : (
            <AuthForm />
          )}
          <div className="footnote">QuantLab · &ldquo;Skill, or luck? Let&apos;s find out.&rdquo;</div>
        </div>
      )}
    </>
  );
}
