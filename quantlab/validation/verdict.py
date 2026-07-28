"""
Robustness verdict — one honest read across every validation test.

No single test is decisive. Walk-forward catches parameters that don't survive
out-of-sample; Monte Carlo catches dependence on trade ordering; sensitivity
catches lucky-spike parameters; regime analysis catches strategies that only
work in one market condition. This module gathers their signals and states a
combined judgement — including when the tests disagree, which is itself
informative.
"""

from __future__ import annotations

from dataclasses import dataclass

from quantlab.validation.montecarlo import MonteCarloResult
from quantlab.validation.regimes import RegimeResult
from quantlab.validation.sensitivity import SensitivityResult
from quantlab.validation.walkforward import WalkForwardResult


@dataclass
class RobustnessVerdict:
    """A combined, plain-language read of a strategy's robustness."""

    walk_forward_ok: bool
    monte_carlo_ok: bool
    sensitivity_ok: bool
    regime_ok: bool
    notes: list[str]

    @property
    def score(self) -> int:
        """How many of the four tests the strategy passed."""
        return sum([
            self.walk_forward_ok, self.monte_carlo_ok,
            self.sensitivity_ok, self.regime_ok,
        ])

    def summary(self) -> str:
        checks = [
            ("Walk-forward (out-of-sample)", self.walk_forward_ok),
            ("Monte Carlo (trade ordering)", self.monte_carlo_ok),
            ("Sensitivity (parameter plateau)", self.sensitivity_ok),
            ("Regime (all market conditions)", self.regime_ok),
        ]
        lines = ["  Validation scorecard:", ""]
        for label, ok in checks:
            mark = "PASS" if ok else "FAIL"
            lines.append(f"    [{mark}]  {label}")

        lines.append("")
        lines.append(f"  Score: {self.score} / 4 tests passed")
        lines.append("")

        if self.score == 4:
            lines.append("  => Robust across every test. As trustworthy as a")
            lines.append("     backtest gets — though still not a guarantee.")
        elif self.score >= 2:
            lines.append("  => Mixed evidence. Some tests pass, others flag risk.")
            lines.append("     Treat any live edge as unproven.")
        else:
            lines.append("  => Fails most tests. The headline return is very")
            lines.append("     likely an artifact of this one dataset.")

        if self.notes:
            lines.append("")
            lines.append("  Notes:")
            for n in self.notes:
                lines.append(f"    - {n}")
        return "\n".join(lines)


def build_verdict(
    walk_forward: WalkForwardResult,
    monte_carlo: MonteCarloResult,
    sensitivity: SensitivityResult,
    regimes: RegimeResult,
) -> RobustnessVerdict:
    """Combine the four validation results into one judgement."""
    notes: list[str] = []

    # Walk-forward: passes if out-of-sample stays positive and degradation modest.
    wf_ok = walk_forward.avg_out_of_sample > 0 and walk_forward.degradation < 15
    if not wf_ok:
        notes.append(
            f"Walk-forward degradation {walk_forward.degradation:+.1f}pp: "
            f"parameters don't hold up out-of-sample."
        )

    # Monte Carlo: passes if profit is likely across orderings.
    mc_ok = monte_carlo.prob_profit >= 70
    if monte_carlo.n_trades < 30:
        notes.append(
            f"Monte Carlo ran on only {monte_carlo.n_trades} trades; "
            f"needs 30+ to be meaningful."
        )

    # Sensitivity: passes on a broad profitable plateau.
    sens_ok = sensitivity.profitable_fraction >= 60
    if sens_ok:
        notes.append(
            f"Sensitivity plateau: {sensitivity.profitable_fraction:.0f}% of "
            f"parameter combinations profitable."
        )

    # Regime: passes if no regime shows a large loss.
    worst_regime = min(
        (p.strategy_return for p in regimes.performances), default=0.0
    )
    regime_ok = worst_regime > -10 and len(regimes.performances) > 0

    # Flag disagreement explicitly — it's the interesting case.
    if sens_ok and not wf_ok:
        notes.append(
            "Sensitivity and walk-forward disagree: parameters are robust "
            "within this period but not consistent across time. Parameter-"
            "robustness and temporal-robustness are different things."
        )

    return RobustnessVerdict(
        walk_forward_ok=wf_ok,
        monte_carlo_ok=mc_ok,
        sensitivity_ok=sens_ok,
        regime_ok=regime_ok,
        notes=notes,
    )