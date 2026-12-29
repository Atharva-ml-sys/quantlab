"use client";

import { useEffect, useRef } from "react";
import { createChart, AreaSeries, LineSeries, createSeriesMarkers } from "lightweight-charts";
import { ChartSpline, Loader2, TriangleAlert } from "lucide-react";

function toSeriesData(curve) {
  return curve.map((p) => ({ time: p.date, value: p.equity }));
}

function ChartCanvas({ equityCurve, benchmarkCurve, trades }) {
  const containerRef = useRef(null);
  const chartRef = useRef(null);

  useEffect(() => {
    if (!containerRef.current) return;

    const chart = createChart(containerRef.current, {
      autoSize: true,
      layout: {
        background: { color: "transparent" },
        textColor: "#808c8a",
        // A canvas can't resolve CSS variables, so pass the computed font.
        fontFamily: getComputedStyle(containerRef.current).fontFamily,
        fontSize: 11,
        attributionLogo: false,
      },
      grid: {
        vertLines: { color: "rgba(255,255,255,0.025)" },
        horzLines: { color: "rgba(255,255,255,0.045)" },
      },
      rightPriceScale: { borderVisible: false },
      timeScale: {
        borderVisible: false,
        fixLeftEdge: true,
        fixRightEdge: true,
      },
      crosshair: {
        vertLine: { color: "rgba(255,255,255,0.25)", labelBackgroundColor: "#1a2423" },
        horzLine: { color: "rgba(255,255,255,0.25)", labelBackgroundColor: "#1a2423" },
      },
      handleScroll: false,
      handleScale: false,
    });

    const strategySeries = chart.addSeries(AreaSeries, {
      lineColor: "#4fe0cb",
      topColor: "rgba(79,224,203,0.24)",
      bottomColor: "rgba(79,224,203,0)",
      lineWidth: 2,
      priceLineVisible: false,
      lastValueVisible: true,
      crosshairMarkerRadius: 4,
      priceFormat: { type: "custom", formatter: (v) => `₹${Math.round(v).toLocaleString("en-IN")}` },
    });

    const benchmarkSeries = chart.addSeries(LineSeries, {
      color: "#808c8a",
      lineWidth: 1,
      lineStyle: 1,
      priceLineVisible: false,
      lastValueVisible: false,
      crosshairMarkerVisible: false,
    });

    chartRef.current = { chart, strategySeries, benchmarkSeries };

    return () => {
      chart.remove();
      chartRef.current = null;
    };
  }, []);

  useEffect(() => {
    const ctx = chartRef.current;
    if (!ctx || !equityCurve?.length) return;
    const { chart, strategySeries, benchmarkSeries } = ctx;

    strategySeries.setData(toSeriesData(equityCurve));
    if (benchmarkCurve?.length) benchmarkSeries.setData(toSeriesData(benchmarkCurve));

    if (trades?.length) {
      const equityByDate = new Map(equityCurve.map((p) => [p.date, p.equity]));
      const markers = trades
        .filter((t) => equityByDate.has(t.date))
        .map((t) => ({
          time: t.date,
          position: t.side === "buy" ? "belowBar" : "aboveBar",
          color: t.side === "buy" ? "#4fe0cb" : "#808c8a",
          shape: t.side === "buy" ? "arrowUp" : "arrowDown",
          size: 0.8,
        }));
      createSeriesMarkers(strategySeries, markers);
    }

    chart.timeScale().fitContent();
  }, [equityCurve, benchmarkCurve, trades]);

  return <div ref={containerRef} className="chart-canvas drawn" />;
}

const GHOST_CURVE =
  "M0 78 L8 74 L15 76 L23 66 L31 69 L39 57 L46 61 L54 48 L62 52 L70 38 L77 43 L85 29 L92 32 L100 20";

function GhostCurve({ className = "" }) {
  return (
    <svg className={`ghost ${className}`} viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
      <path d={GHOST_CURVE} />
    </svg>
  );
}

function ChartLoading() {
  return (
    <div className="chart-canvas chart-loading" role="status">
      <GhostCurve />
      <GhostCurve className="trace" />
      <div className="loading-pill">
        <Loader2 size={14} className="animate-spin" />
        Running backtest
      </div>
    </div>
  );
}

export default function EquityChart({ symbol, strategyLabel, equityCurve, benchmarkCurve, trades, loading, error, actions }) {
  const hasData = equityCurve?.length > 0;

  return (
    <div className="panel p1 equity-panel">
      <div className="panel-head">
        <div className="panel-title">
          Equity curve {symbol && <span className="accent">/ {symbol}</span>}
        </div>
        <div className="chart-legend">
          {hasData && (
            <>
              <div className="leg">
                <span className="swatch" style={{ background: "var(--teal)" }} />
                {strategyLabel || "Strategy"}
              </div>
              <div className="leg">
                <span className="swatch dashed" />
                Buy &amp; hold
              </div>
            </>
          )}
          {actions}
        </div>
      </div>

      {loading ? (
        <ChartLoading />
      ) : error ? (
        <div className="chart-canvas flex items-center justify-center px-[18px]">
          <div className="run-error" role="alert">
            <TriangleAlert size={14} strokeWidth={2.5} />
            <span>{error}</span>
          </div>
        </div>
      ) : hasData ? (
        <ChartCanvas equityCurve={equityCurve} benchmarkCurve={benchmarkCurve} trades={trades} />
      ) : (
        <div className="chart-canvas chart-empty">
          <ChartSpline size={28} strokeWidth={1.5} />
          Run a backtest to see the equity curve.
        </div>
      )}
    </div>
  );
}
