import { fmtPct, fmtNum } from "@/lib/format";
import { timeInMarketPct } from "@/lib/trades";

const negClass = (text) => (text?.startsWith("-") ? "neg" : "");

function Row({ label, strategy, benchmark }) {
  return (
    <tr>
      <td>{label}</td>
      <td className={negClass(strategy) || "strat-col"}>{strategy}</td>
      <td className={negClass(benchmark)}>{benchmark}</td>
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
