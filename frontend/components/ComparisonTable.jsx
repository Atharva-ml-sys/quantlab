import { fmtPct, fmtNum } from "@/lib/format";

function timeInMarketPct(trades, equityCurve) {
  if (!trades?.length || !equityCurve?.length) return null;
  const indexByDate = new Map(equityCurve.map((p, i) => [p.date, i]));
  const lastIndex = equityCurve.length - 1;

  let daysInMarket = 0;
  let entryIndex = null;
  for (const t of trades) {
    const idx = indexByDate.get(t.date);
    if (idx === undefined) continue;
    if (t.side === "buy") {
      entryIndex = idx;
    } else if (t.side === "sell" && entryIndex !== null) {
      daysInMarket += idx - entryIndex;
      entryIndex = null;
    }
  }
  if (entryIndex !== null) daysInMarket += lastIndex - entryIndex;

  return (daysInMarket / lastIndex) * 100;
}

function Row({ label, strategy, benchmark, strategyClass }) {
  return (
    <tr>
      <td>{label}</td>
      <td className={`strat-col ${strategyClass || ""}`}>{strategy}</td>
      <td className={benchmark?.startsWith("-") ? "neg" : ""}>{benchmark}</td>
    </tr>
  );
}

export default function ComparisonTable({ comparison, strategyLabel, trades, equityCurve, loading }) {
  const timeInMarket = timeInMarketPct(trades, equityCurve);

  return (
    <div className="panel p3">
      <div className="panel-head">
        <div className="panel-title">Versus benchmark</div>
      </div>
      {loading ? (
        <div className="flex flex-col gap-2 p-[18px]">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="skeleton h-[34px] w-full" />
          ))}
        </div>
      ) : comparison ? (
        <table className="cmp-table">
          <thead>
            <tr>
              <th>Metric</th>
              <th>{strategyLabel || "Strategy"}</th>
              <th>Buy &amp; hold</th>
            </tr>
          </thead>
          <tbody>
            <Row
              label="Total return"
              strategy={fmtPct(comparison.strategy_return)}
              benchmark={fmtPct(comparison.benchmark_return)}
            />
            <Row
              label="Sharpe"
              strategy={fmtNum(comparison.strategy_sharpe)}
              benchmark={fmtNum(comparison.benchmark_sharpe)}
            />
            <Row
              label="Max drawdown"
              strategy={fmtPct(comparison.strategy_max_dd)}
              benchmark={fmtPct(comparison.benchmark_max_dd)}
            />
            {timeInMarket !== null && (
              <Row label="Time in market" strategy={`${timeInMarket.toFixed(1)}%`} benchmark="100.0%" />
            )}
          </tbody>
        </table>
      ) : (
        <div className="text-text-dim text-[12px] py-6 px-[18px] text-center">Run a backtest to compare.</div>
      )}
    </div>
  );
}
