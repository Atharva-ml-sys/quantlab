"use client";

import { useEffect, useState, useCallback } from "react";
import CommandBar from "@/components/CommandBar";
import EquityChart from "@/components/EquityChart";
import MetricsGrid from "@/components/MetricsGrid";
import ComparisonTable from "@/components/ComparisonTable";
import SensitivityHeatmap from "@/components/SensitivityHeatmap";
import VerdictPanel from "@/components/VerdictPanel";
import PaperTradingView from "@/components/PaperTradingView";
import { getSymbols, getStrategies, runBacktest, runValidation, ApiError } from "@/lib/api";
import { fmtDateRange } from "@/lib/format";

const DEFAULT_SYMBOL = "RELIANCE.NS";
const DEFAULT_STRATEGY = "sma_crossover";

export default function Home() {
  const [view, setView] = useState("backtest");
  const [symbols, setSymbols] = useState([]);
  const [strategies, setStrategies] = useState([]);
  const [symbol, setSymbol] = useState(DEFAULT_SYMBOL);
  const [strategyKey, setStrategyKey] = useState(DEFAULT_STRATEGY);
  const [params, setParams] = useState({ short_window: 20, long_window: 50 });

  const [bootError, setBootError] = useState(null);
  const [backtestLoading, setBacktestLoading] = useState(false);
  const [backtestError, setBacktestError] = useState(null);
  const [result, setResult] = useState(null);

  const [validationLoading, setValidationLoading] = useState(false);
  const [validationError, setValidationError] = useState(null);
  const [validation, setValidation] = useState(null);

  useEffect(() => {
    Promise.all([getSymbols(), getStrategies()])
      .then(([syms, strats]) => {
        setSymbols(syms);
        setStrategies(strats);
      })
      .catch((e) => setBootError(e instanceof ApiError ? e.message : "Failed to load."));
  }, []);

  const strategy = strategies.find((s) => s.key === strategyKey);

  const handleStrategyChange = useCallback(
    (key) => {
      setStrategyKey(key);
      const s = strategies.find((s) => s.key === key);
      if (s) {
        const defaults = {};
        s.parameters.forEach((p) => (defaults[p.key] = p.default));
        setParams(defaults);
      }
    },
    [strategies]
  );

  const handleParamChange = useCallback((key, value) => {
    setParams((prev) => ({ ...prev, [key]: value }));
  }, []);

  const handleRun = useCallback(async () => {
    setBacktestLoading(true);
    setBacktestError(null);
    setValidation(null);
    setValidationError(null);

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
      setResult(data);
      backtestOk = true;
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
      setValidation(data);
    } catch (e) {
      setValidationError(e instanceof ApiError ? e.message : "Validation failed.");
    } finally {
      setValidationLoading(false);
    }
  }, [symbol, strategyKey, params]);

  const statusText = bootError
    ? bootError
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
        onStrategyChange={handleStrategyChange}
        strategy={strategy}
        params={params}
        onParamChange={handleParamChange}
        onRun={handleRun}
        loading={backtestLoading}
        statusText={statusText}
        statusError={!!bootError}
        view={view}
        onViewChange={setView}
      />

      {view === "backtest" ? (
        <>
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
        </>
      ) : (
        <>
          <PaperTradingView symbols={symbols} />
          <div className="footnote">QuantLab · &ldquo;Skill, or luck? Let&apos;s find out.&rdquo;</div>
        </>
      )}
    </>
  );
}
