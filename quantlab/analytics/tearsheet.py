"""
Tearsheet — the complete report for one backtest, in text and charts.

A tearsheet is what a fund sends an investor: performance, risk, behaviour,
and a benchmark comparison in one place. Ours renders two charts — the equity
curve against buy-and-hold, and an underwater (drawdown) plot showing how deep
and how long the account spent below its previous peak.

These are the same visuals the Phase 5 dashboard will render interactively.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # render to file, no GUI window needed
import matplotlib.pyplot as plt
import pandas as pd

from quantlab.analytics.benchmark import Comparison
from quantlab.analytics.metrics import drawdown_series

# QuantLab palette — matches the dark terminal identity of the docs and,
# later, the dashboard.
BG = "#070b16"
PANEL = "#0d1526"
GRID = "#1c2740"
TEXT = "#d7e0ef"
MUTED = "#6b7f9e"
SIGNAL = "#4fd8c4"   # strategy
ALERT = "#f0a94c"    # benchmark
DANGER = "#e2574c"   # drawdown fill


def _style_axis(ax: plt.Axes, title: str, ylabel: str) -> None:
    """Apply the shared dark styling to one axis."""
    ax.set_facecolor(PANEL)
    ax.set_title(title, color=TEXT, fontsize=11, pad=10, loc="left")
    ax.set_ylabel(ylabel, color=MUTED, fontsize=9)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(True, color=GRID, linewidth=0.6, alpha=0.8)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_color(GRID)


def plot_tearsheet(
    strategy_equity: pd.DataFrame,
    benchmark_equity: pd.DataFrame,
    title: str,
    output_path: Path,
    strategy_label: str = "Strategy",
) -> Path:
    """
    Render the two-panel tearsheet chart and save it as a PNG.

    Top panel: both equity curves, so relative performance is obvious.
    Bottom panel: the strategy's underwater plot — every dip below zero is a
    stretch spent under a previous peak.
    """
    fig, (ax_eq, ax_dd) = plt.subplots(
        2, 1, figsize=(11, 7), sharex=True,
        gridspec_kw={"height_ratios": [2.2, 1]},
    )
    fig.patch.set_facecolor(BG)

    s_dates = pd.to_datetime(strategy_equity["date"])
    s_equity = strategy_equity["equity"].astype(float)
    b_dates = pd.to_datetime(benchmark_equity["date"])
    b_equity = benchmark_equity["equity"].astype(float)

    # --- Equity curves ---
    ax_eq.plot(s_dates, s_equity, color=SIGNAL, linewidth=1.8, label=strategy_label)
    ax_eq.plot(b_dates, b_equity, color=ALERT, linewidth=1.4,
               linestyle="--", label="Buy & hold")
    ax_eq.axhline(float(s_equity.iloc[0]), color=MUTED, linewidth=0.8, alpha=0.5)
    _style_axis(ax_eq, title, "Account value")
    legend = ax_eq.legend(facecolor=PANEL, edgecolor=GRID, fontsize=9, loc="upper left")
    for text in legend.get_texts():
        text.set_color(TEXT)

    # --- Underwater plot ---
    dd = drawdown_series(s_equity)
    ax_dd.fill_between(s_dates, dd, 0, color=DANGER, alpha=0.35)
    ax_dd.plot(s_dates, dd, color=DANGER, linewidth=1.2)
    _style_axis(ax_dd, "Drawdown (below previous peak)", "%")
    ax_dd.set_xlabel("")

    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=130, facecolor=BG, bbox_inches="tight")
    plt.close(fig)
    return output_path


def print_tearsheet(comparison: Comparison, symbol: str, period: str) -> None:
    """Print the full text report: headline, side-by-side table, and verdict."""
    line = "=" * 58
    print(f"\n{line}")
    print(f"TEARSHEET — {comparison.strategy_name} on {symbol}")
    print(f"{period}")
    print(line)

    print("\nPERFORMANCE")
    print(comparison.strategy_metrics.summary())

    print("\nTRADE BEHAVIOUR")
    print(comparison.strategy_trades.summary())

    print(f"\n{line}")
    print("VERSUS BUY & HOLD")
    print(line)
    print(comparison.table())

    print(f"\n{line}")
    print("VERDICT")
    print(line)
    print(comparison.verdict())