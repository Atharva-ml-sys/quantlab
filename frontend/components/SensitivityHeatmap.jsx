import { Fragment } from "react";

// Losses in red, gains in mint; the stronger the result, the more solid the cell.
function cellStyle(value, scale) {
  const strength = Math.min(1, Math.abs(value) / scale);
  const alpha = 0.1 + 0.85 * strength;
  const gain = value >= 0;
  return {
    background: `rgba(${gain ? "79,224,203" : "242,109,91"},${alpha.toFixed(3)})`,
    // Dark text once the fill is bright enough to need it.
    color: alpha > (gain ? 0.55 : 0.75) ? "#04120f" : "#ffffff",
  };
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
                    style={cellStyle(v, scale)}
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
