const RING_R = 30;
const CIRCUMFERENCE = 2 * Math.PI * RING_R;

// beatsBenchmark defaults to true so callers that only care about the score
// (the ring's colour) keep the original thresholds.
function verdictLabel(score, beatsBenchmark = true) {
  // Robust but worse than buy & hold is not a validated edge: cap the label.
  if (score >= 4 && !beatsBenchmark)
    return { text: "Mixed evidence", sub: "edge unproven · trails buy & hold", color: "var(--teal)" };
  if (score >= 4) return { text: "Strong evidence", sub: "edge validated", color: "var(--green)" };
  if (score === 3) return { text: "Mixed evidence", sub: "edge unproven", color: "var(--teal)" };
  if (score === 2) return { text: "Weak evidence", sub: "edge doubtful", color: "var(--teal-dim)" };
  return { text: "No evidence", sub: "edge rejected", color: "var(--red)" };
}

function Ring({ score }) {
  const { color } = verdictLabel(score);
  const offset = CIRCUMFERENCE * (1 - score / 4);
  return (
    <svg className="ring-svg" width="72" height="72" viewBox="0 0 72 72">
      <circle cx="36" cy="36" r={RING_R} fill="none" stroke="#1c1c1c" strokeWidth="6" />
      <circle
        cx="36"
        cy="36"
        r={RING_R}
        fill="none"
        stroke={color}
        strokeWidth="6"
        strokeLinecap="round"
        strokeDasharray={CIRCUMFERENCE}
        strokeDashoffset={offset}
        transform="rotate(-90 36 36)"
        style={{ filter: `drop-shadow(0 0 4px ${color}80)`, transition: "stroke-dashoffset 0.8s ease" }}
      />
      <text x="36" y="41" textAnchor="middle" fontFamily="var(--font-mono)" fontSize="20" fontWeight="700" fill={color}>
        {score}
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

// DSR is a probability (0-1), so "above zero" means nothing; 0.95 is the
// conventional bar for the Sharpe being more than multiple-testing luck.
const DSR_THRESHOLD = 0.95;

// Truncate, don't round: 0.949 must not read "0.95" while styled as a warning.
const formatDsr = (dsr) => (Math.floor(dsr * 100) / 100).toFixed(2);

function DeflatedSharpeBadge({ dsr, trials }) {
  // Null for strategies with no parameter sweep, e.g. buy & hold.
  if (dsr == null || trials == null) return null;
  const significant = dsr >= DSR_THRESHOLD;
  return (
    <div
      className={`bench-badge ${significant ? "beats" : "warns"}`}
      title={`Probability that the true Sharpe beats the best expected by luck across ${trials} trials. ${DSR_THRESHOLD} or higher is significant.`}
    >
      <span className="bench-title">
        Deflated Sharpe
        <span className="bench-sub">
          {significant ? "unlikely to be luck" : "may be a multiple-testing artifact"}
        </span>
      </span>
      <span className="bench-alpha">
        {formatDsr(dsr)} (N={trials} trials)
      </span>
    </div>
  );
}

export default function VerdictPanel({ validation, loading, error }) {
  return (
    <div className="panel p5" style={{ flex: 1 }}>
      <div className="panel-head">
        <div className="panel-title">Robustness verdict</div>
      </div>

      <div className="panel-body">
      {loading ? (
        <>
          <div className="verdict-ring">
            <div className="skeleton" style={{ width: 72, height: 72, borderRadius: "50%" }} />
            <div className="flex flex-col gap-2">
              <div className="skeleton h-6 w-16" />
              <div className="skeleton h-3 w-24" />
            </div>
          </div>
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="skeleton h-[42px] w-full mb-2" />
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
                  <div className="num" style={{ color }}>
                    {validation.verdict_score}
                    <span style={{ fontSize: 15, color: "var(--text-dim)" }}> / 4</span>
                  </div>
                  <div className="lbl" style={{ color }}>
                    {text}
                  </div>
                  <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 2 }}>{sub}</div>
                </div>
              </div>
            );
          })()}

          <CheckRow
            index={1}
            pass={validation.verdict_walk_forward_ok}
            label="Walk-forward"
            sub={
              validation.wf_degradation > 0
                ? `out-of-sample degraded ${validation.wf_degradation.toFixed(1)}pp`
                : `out-of-sample held, ${Math.abs(validation.wf_degradation).toFixed(1)}pp better`
            }
          />
          <CheckRow
            index={2}
            pass={validation.verdict_monte_carlo_ok}
            label="Monte Carlo"
            sub={`${validation.mc_prob_profit.toFixed(0)}% prob. profit over ${validation.mc_n_trades} trades`}
          />
          <CheckRow
            index={3}
            pass={validation.verdict_sensitivity_ok}
            label="Sensitivity"
            sub={`${validation.sens_profitable_pct.toFixed(0)}% params profitable`}
          />
          <CheckRow
            index={4}
            pass={validation.verdict_regime_ok}
            label="Regime"
            sub={`tested across ${validation.regimes.map((r) => r.regime).join(" / ")}`}
          />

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
