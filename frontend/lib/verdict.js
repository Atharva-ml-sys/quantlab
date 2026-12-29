// How a validation response reads as a verdict. Shared by the on-screen panel
// and the PDF report so the two can't drift apart.

// beatsBenchmark defaults to true so callers that only care about the score
// (the ring's colour) keep the original thresholds.
export function verdictLabel(score, beatsBenchmark = true) {
  // Robust but worse than buy & hold is not a validated edge: cap the label.
  if (score >= 4 && !beatsBenchmark)
    return { text: "Mixed evidence", sub: "edge unproven · trails buy & hold", color: "var(--teal)" };
  if (score >= 4) return { text: "Strong evidence", sub: "edge validated", color: "var(--green)" };
  if (score === 3) return { text: "Mixed evidence", sub: "edge unproven", color: "var(--teal)" };
  if (score === 2) return { text: "Weak evidence", sub: "edge doubtful", color: "var(--teal-dim)" };
  return { text: "No evidence", sub: "edge rejected", color: "var(--red)" };
}

/** The four checks behind the 0-4 score. */
export function verdictChecks(v) {
  return [
    {
      label: "Walk-forward",
      pass: v.verdict_walk_forward_ok,
      sub:
        v.wf_degradation > 0
          ? `out-of-sample degraded ${v.wf_degradation.toFixed(1)}pp`
          : `out-of-sample held, ${Math.abs(v.wf_degradation).toFixed(1)}pp better`,
    },
    {
      label: "Monte Carlo",
      pass: v.verdict_monte_carlo_ok,
      sub: `${v.mc_prob_profit.toFixed(0)}% prob. profit over ${v.mc_n_trades} trades`,
    },
    {
      label: "Sensitivity",
      pass: v.verdict_sensitivity_ok,
      sub: `${v.sens_profitable_pct.toFixed(0)}% params profitable`,
    },
    {
      label: "Regime",
      pass: v.verdict_regime_ok,
      sub: `tested across ${v.regimes.map((r) => r.regime).join(" / ")}`,
    },
  ];
}

// DSR is a probability (0-1), so "above zero" means nothing; 0.95 is the
// conventional bar for the Sharpe being more than multiple-testing luck.
export const DSR_THRESHOLD = 0.95;

/** Display form of the deflated Sharpe, or null when it's undefined (e.g. buy & hold). */
export function describeDsr(dsr, trials) {
  if (dsr == null || trials == null) return null;
  const significant = dsr >= DSR_THRESHOLD;
  return {
    significant,
    // Truncate, don't round: 0.949 must not read "0.95" while styled as a warning.
    value: `${(Math.floor(dsr * 100) / 100).toFixed(2)} (N=${trials} trials)`,
    sub: significant ? "unlikely to be luck" : "may be a multiple-testing artifact",
  };
}
