import { DSR_THRESHOLD, describeDsr, verdictChecks, verdictLabel } from "@/lib/verdict";

const RING_R = 52;
const CIRCUMFERENCE = 2 * Math.PI * RING_R;
const SEGMENT_GAP = 14; // room for the rounded ends between segments
const SEGMENT = CIRCUMFERENCE / 4 - SEGMENT_GAP;

/** The score as four ring segments, one per check passed. */
function Ring({ score }) {
  const { color } = verdictLabel(score);
  return (
    <svg width="132" height="132" viewBox="0 0 132 132" role="img" aria-label={`${score} of 4 checks passed`}>
      {[0, 1, 2, 3].map((i) => (
        <circle
          key={i}
          className={i < score ? "ring-seg" : undefined}
          cx="66"
          cy="66"
          r={RING_R}
          fill="none"
          stroke={i < score ? color : "rgba(255,255,255,0.08)"}
          strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={`${SEGMENT} ${CIRCUMFERENCE - SEGMENT}`}
          strokeDashoffset={-SEGMENT_GAP / 2}
          transform={`rotate(${i * 90 - 90} 66 66)`}
          style={{ animationDelay: `${i * 0.12}s` }}
        />
      ))}
      <text x="66" y="77" textAnchor="middle" fontFamily="var(--font-mono)" fontWeight="700">
        <tspan fontSize="34" fill="#ffffff">{score}</tspan>
        <tspan fontSize="15" fill="var(--text-dim)" dx="3">/4</tspan>
      </text>
    </svg>
  );
}

function CheckRow({ index, pass, label, sub }) {
  return (
    <div className={`check-row cr${index}`}>
      <span className={`check-badge ${pass ? "pass" : "fail"}`}>{pass ? "PASS" : "FAIL"}</span>
      <span className="check-label">
        {label}
        <span className="sub">{sub}</span>
      </span>
    </div>
  );
}

// The benchmark gate: separate from the 0-4 robustness score.
function BenchmarkBadge({ beats, alpha }) {
  if (beats === undefined || alpha === undefined) return null;
  const sign = alpha > 0 ? "+" : "";
  return (
    <div className={`bench-badge ${beats ? "beats" : "trails"}`}>
      <span className="bench-title">{beats ? "Beats buy & hold" : "Underperforms buy & hold"}</span>
      <span className="bench-alpha">
        {sign}
        {alpha.toFixed(1)}pp alpha
      </span>
    </div>
  );
}

function DeflatedSharpeBadge({ dsr, trials }) {
  // Null for strategies with no parameter sweep, e.g. buy & hold.
  const info = describeDsr(dsr, trials);
  if (!info) return null;
  return (
    <div
      className={`bench-badge ${info.significant ? "beats" : "warns"}`}
      title={`Probability that the true Sharpe beats the best expected by luck across ${trials} trials. ${DSR_THRESHOLD} or higher is significant.`}
    >
      <span className="bench-title">
        Deflated Sharpe
        <span className="bench-sub">{info.sub}</span>
      </span>
      <span className="bench-alpha">{info.value}</span>
    </div>
  );
}

export default function VerdictPanel({ validation, loading, error }) {
  return (
    <div className="panel p5">
      <div className="panel-head">
        <div className="panel-title">Robustness verdict</div>
      </div>

      <div className="panel-body">
      {loading ? (
        <>
          <div className="verdict-ring">
            <div className="skeleton" style={{ width: 120, height: 120, borderRadius: "50%" }} />
            <div className="flex flex-col items-center gap-2">
              <div className="skeleton h-5 w-36" />
              <div className="skeleton h-3 w-24" />
            </div>
          </div>
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="skeleton h-[56px] w-full mb-2" />
          ))}
          <div className="text-[11px] text-text-dim mt-3">
            Running walk-forward, Monte Carlo, sensitivity &amp; regime tests…
          </div>
        </>
      ) : error ? (
        <div className="text-text-dim text-[12px] py-6 text-center">{error}</div>
      ) : !validation ? (
        <div className="text-text-dim text-[12px] py-6 text-center">
          Run a backtest, then validate to see the robustness verdict.
        </div>
      ) : (
        <>
          {(() => {
            const { text, sub, color } = verdictLabel(
              validation.verdict_score,
              validation.verdict_beats_benchmark,
            );
            return (
              <div className="verdict-ring">
                <Ring score={validation.verdict_score} />
                <div className="verdict-txt">
                  <div className="lbl" style={{ color }}>
                    {text}
                  </div>
                  <div className="cap">{sub}</div>
                </div>
              </div>
            );
          })()}

          {verdictChecks(validation).map((check, i) => (
            <CheckRow key={check.label} index={i + 1} {...check} />
          ))}

          <BenchmarkBadge
            beats={validation.verdict_beats_benchmark}
            alpha={validation.verdict_alpha_pct}
          />
          <DeflatedSharpeBadge
            dsr={validation.verdict_deflated_sharpe}
            trials={validation.verdict_dsr_trials}
          />

          {validation.verdict_notes?.length > 0 && (
            <div className="note">{validation.verdict_notes.at(-1)}</div>
          )}
        </>
      )}
      </div>
    </div>
  );
}
