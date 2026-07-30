"use client";

import { useEffect, useRef } from "react";
import { createChart, AreaSeries, LineSeries, createSeriesMarkers } from "lightweight-charts";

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
        background: { color: "#08090c" },
        textColor: "#565e6d",
        fontFamily: "var(--font-mono)",
        fontSize: 10,
        attributionLogo: false,
      },
      grid: {
        vertLines: { color: "rgba(255,255,255,0.015)" },
        horzLines: { color: "rgba(255,255,255,0.02)" },
      },
      rightPriceScale: { borderColor: "#171a22", textColor: "#565e6d" },
      timeScale: {
        borderColor: "#171a22",
        fixLeftEdge: true,
        fixRightEdge: true,
      },
      crosshair: {
        vertLine: { color: "#2a3040", labelBackgroundColor: "#12151c" },
        horzLine: { color: "#2a3040", labelBackgroundColor: "#12151c" },
      },
      handleScroll: false,
      handleScale: false,
    });

    const strategySeries = chart.addSeries(AreaSeries, {
      lineColor: "#4fe0cb",
      topColor: "rgba(79,224,203,0.28)",
      bottomColor: "rgba(79,224,203,0)",
      lineWidth: 2,
      priceLineVisible: false,
      lastValueVisible: true,
      crosshairMarkerRadius: 4,
      priceFormat: { type: "custom", formatter: (v) => `₹${Math.round(v).toLocaleString("en-IN")}` },
    });

    const benchmarkSeries = chart.addSeries(LineSeries, {
      color: "rgba(217,158,86,0.6)",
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
          color: t.side === "buy" ? "#4fe0cb" : "#f5b455",
          shape: t.side === "buy" ? "arrowUp" : "arrowDown",
          size: 0.8,
        }));
      createSeriesMarkers(strategySeries, markers);
    }

    chart.timeScale().fitContent();
  }, [equityCurve, benchmarkCurve, trades]);

  return <div ref={containerRef} className="chart-canvas" />;
}

export default function EquityChart({ symbol, strategyLabel, equityCurve, benchmarkCurve, trades, loading, error }) {
  const hasData = equityCurve?.length > 0;

  return (
    <div className="panel p1">
      <div className="panel-head">
        <div className="panel-title">
          Equity curve {symbol && <span className="accent">/ {symbol}</span>}
        </div>
        {hasData && (
          <div className="chart-legend">
            <div className="leg">
              <span className="swatch" style={{ background: "var(--teal)" }} />
              {strategyLabel || "Strategy"}
            </div>
            <div className="leg">
              <span className="swatch dashed" />
              Buy &amp; hold
            </div>
          </div>
        )}
      </div>

      {loading ? (
        <div className="chart-canvas skeleton" />
      ) : error ? (
        <div className="chart-canvas flex items-center justify-center text-text-dim text-[12px]">
          {error}
        </div>
      ) : hasData ? (
        <ChartCanvas equityCurve={equityCurve} benchmarkCurve={benchmarkCurve} trades={trades} />
      ) : (
        <div className="chart-canvas flex items-center justify-center text-text-dim text-[12px]">
          Run a backtest to see the equity curve.
        </div>
      )}
    </div>
  );
}
