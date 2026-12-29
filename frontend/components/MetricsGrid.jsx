import CountUp from "./CountUp";
import { fmtPct, fmtNum, signClass } from "@/lib/format";

function MetricCard({ label, value, valueClass, sub }) {
  return (
    <div className="metric">
      <div className="m-label">{label}</div>
      <div className={`m-value ${valueClass || ""}`}>{value}</div>
      {sub && <div className="m-sub">{sub}</div>}
    </div>
  );
}

function MetricSkeleton() {
  return (
    <div className="metric">
      <div className="skeleton h-[14px] w-20 mb-[14px]" />
      <div className="skeleton h-[32px] w-28 max-w-full" />
      <div className="skeleton h-[12px] w-16 mt-[12px]" />
    </div>
  );
}

export default function MetricsGrid({ metrics, comparison, loading }) {
  return (
    <div className="panel p2">
      <div className="panel-head">
        <div className="panel-title">Performance</div>
        <div className="tag">after Indian costs</div>
      </div>
      <div className="metrics-grid">
        {loading ? (
          <>
            <MetricSkeleton />
            <MetricSkeleton />
            <MetricSkeleton />
            <MetricSkeleton />
          </>
        ) : metrics ? (
          <>
            <MetricCard
              label="Total return"
              value={<CountUp value={metrics.total_return_pct} format={fmtPct} />}
              valueClass={signClass(metrics.total_return_pct)}
              sub={`CAGR ${fmtPct(metrics.cagr_pct)}`}
            />
            <MetricCard
              label="Sharpe"
              value={<CountUp value={metrics.sharpe} format={fmtNum} />}
              sub={`Sortino ${fmtNum(metrics.sortino)}`}
            />
            <MetricCard
              label="Max drawdown"
              value={<CountUp value={metrics.max_drawdown_pct} format={fmtPct} />}
              valueClass="neg"
              sub={`${metrics.max_drawdown_duration_days} days`}
            />
            <MetricCard
              label="Alpha"
              value={<CountUp value={comparison?.alpha_pct} format={fmtNum} />}
              valueClass={signClass(comparison?.alpha_pct)}
              sub="vs buy & hold"
            />
          </>
        ) : (
          <>
            <MetricCard label="Total return" value="—" />
            <MetricCard label="Sharpe" value="—" />
            <MetricCard label="Max drawdown" value="—" />
            <MetricCard label="Alpha" value="—" />
          </>
        )}
      </div>
    </div>
  );
}
