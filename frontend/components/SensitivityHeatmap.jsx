import { Fragment } from "react";

const STOPS = [
  { t: 0, c: [215, 48, 39] },
  { t: 0.25, c: [252, 141, 89] },
  { t: 0.5, c: [245, 224, 138] },
  { t: 0.75, c: [145, 207, 96] },
  { t: 1, c: [26, 152, 80] },
];

function lerp(a, b, f) {
  return a + (b - a) * f;
}

function rdylgn(t) {
  const clamped = Math.max(0, Math.min(1, t));
  for (let i = 0; i < STOPS.length - 1; i++) {
    const a = STOPS[i];
    const b = STOPS[i + 1];
    if (clamped >= a.t && clamped <= b.t) {
      const f = (clamped - a.t) / (b.t - a.t);
      const c = a.c.map((v, idx) => Math.round(lerp(v, b.c[idx], f)));
      return `rgb(${c[0]},${c[1]},${c[2]})`;
    }
  }
  return `rgb(${STOPS.at(-1).c.join(",")})`;
}

function colorForValue(value, scale) {
  const t = 0.5 + 0.5 * (value / scale);
  return rdylgn(t);
}

export default function SensitivityHeatmap({ validation, loading, error }) {
  const hasData = validation?.sens_surface?.length > 0;
  // Which two strategy params the grid sweeps (rows, then columns).
  const rowLabel = validation?.sens_row_param || "short window";
  const colLabel = validation?.sens_col_param || "long window";

  let scale = 1;
  if (hasData) {
    const flat = validation.sens_surface.flat().filter((v) => v !== null && v !== undefined);
    scale = Math.max(1, ...flat.map((v) => Math.abs(v)));
  }

  return (
    <div className="panel p4">
      <div className="panel-head">
        <div className="panel-title">
          Parameter sensitivity{" "}
          <span className="accent">
            / {hasData ? `${rowLabel} × ${colLabel}` : "return surface"}
          </span>
        </div>
        {hasData && (
          <div className={`tag ${validation.sens_profitable_pct >= 50 ? "good" : "bad"}`}>
            {validation.sens_profitable_pct.toFixed(0)}% profitable
          </div>
        )}
      </div>

      {loading ? (
        <div className="skeleton m-[18px]" style={{ height: 200 }} />
      ) : error ? (
        <div className="text-text-dim text-[12px] py-6 px-[18px] text-center">{error}</div>
      ) : !hasData ? (
        <div className="text-text-dim text-[12px] py-6 px-[18px] text-center">
          {validation
            ? "This strategy has no parameters to sweep."
            : "Run a backtest, then validate to see the sensitivity surface."}
        </div>
      ) : (
        <div
          className="heatmap"
          style={{ gridTemplateColumns: `auto repeat(${validation.sens_longs.length}, 1fr)` }}
        >
          <div className="hm-axis" />
          {validation.sens_longs.map((l) => (
            <div className="hm-axis" key={`col-${l}`}>
              {l}
            </div>
          ))}

          {validation.sens_shorts.map((s, rowIdx) => (
            <Fragment key={`row-${s}`}>
              <div className="hm-axis">{s}</div>
              {validation.sens_surface[rowIdx].map((v, colIdx) =>
                v === null || v === undefined ? (
                  <div className="hm-cell empty" key={`${rowIdx}-${colIdx}`}>
                    –
                  </div>
                ) : (
                  <div
                    className="hm-cell"
                    key={`${rowIdx}-${colIdx}`}
                    style={{ background: colorForValue(v, scale) }}
                    title={`${rowLabel} ${s} / ${colLabel} ${validation.sens_longs[colIdx]}: ${v.toFixed(1)}%`}
                  >
                    {Math.round(v)}
                  </div>
                )
              )}
            </Fragment>
          ))}
        </div>
      )}
    </div>
  );
}
