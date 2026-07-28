"""
Parameter sensitivity — is a good result a robust plateau or a lucky spike?

A strategy that only works at exactly (20, 50) and loses money at (19, 50) or
(20, 52) hasn't found an edge; it has found a coincidence in one dataset. A
robust strategy sits on a broad plateau where neighbouring parameters all work
reasonably. This module sweeps a grid of parameters and returns the surface,
which the tearsheet renders as a heatmap: a green island is trustworthy, an
isolated green cell in a red field is an overfitting red flag.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from quantlab.analytics.metrics import compute_metrics
from quantlab.engine.costs import CostModel
from quantlab.engine.engine import Engine
from quantlab.strategies.builtin import SmaCrossover


@dataclass
class SensitivityResult:
    """A grid of returns across short/long SMA combinations."""

    shorts: list[int]
    longs: list[int]
    returns: np.ndarray          # shape (len(shorts), len(longs)); NaN = invalid
    best_params: tuple[int, int]
    best_return: float

    @property
    def profitable_fraction(self) -> float:
        """Share of valid grid cells that are profitable."""
        valid = self.returns[~np.isnan(self.returns)]
        if valid.size == 0:
            return 0.0
        return float((valid > 0).mean() * 100)

    @property
    def neighbours_of_best(self) -> list[float]:
        """Returns of the cells adjacent to the best cell (for island check)."""
        si = self.shorts.index(self.best_params[0])
        li = self.longs.index(self.best_params[1])
        out = []
        for ds in (-1, 0, 1):
            for dl in (-1, 0, 1):
                if ds == 0 and dl == 0:
                    continue
                s, l = si + ds, li + dl
                if 0 <= s < len(self.shorts) and 0 <= l < len(self.longs):
                    v = self.returns[s, l]
                    if not np.isnan(v):
                        out.append(float(v))
        return out

    def summary(self) -> str:
        neigh = self.neighbours_of_best
        neigh_profitable = (
            sum(1 for v in neigh if v > 0) / len(neigh) * 100 if neigh else 0.0
        )
        lines = [
            f"  Grid size              : {len(self.shorts)} x {len(self.longs)}",
            f"  Best params            : {self.best_params[0]}/{self.best_params[1]}"
            f" ({self.best_return:+.2f}%)",
            f"  Profitable cells       : {self.profitable_fraction:.0f}%",
            f"  Best's neighbours +ve  : {neigh_profitable:.0f}%",
        ]
        if self.profitable_fraction >= 60 and neigh_profitable >= 60:
            lines.append("  => Broad profitable plateau: robust to parameter choice.")
        elif neigh_profitable >= 60:
            lines.append("  => Best sits on a local plateau, but the grid is mixed.")
        else:
            lines.append("  => Isolated peak in a weak field: likely overfit.")
        return "\n".join(lines)

    def text_grid(self) -> str:
        """A compact ASCII heatmap for the terminal."""
        header = "  short\\long " + "".join(f"{l:>8}" for l in self.longs)
        rows = [header]
        for i, s in enumerate(self.shorts):
            cells = []
            for j in range(len(self.longs)):
                v = self.returns[i, j]
                if np.isnan(v):
                    cells.append(f"{'--':>8}")
                else:
                    mark = "+" if v > 0 else ""
                    cells.append(f"{mark}{v:>6.1f}%")
            rows.append(f"  {s:>9} " + "".join(cells))
        return "\n".join(rows)


def parameter_sweep(
    candles: pd.DataFrame,
    symbol: str,
    cost_model: CostModel,
    cash: float,
    shorts: list[int],
    longs: list[int],
) -> SensitivityResult:
    """
    Run a backtest for every valid (short, long) combination and collect the
    total return of each into a grid.

    Combinations where short >= long are invalid and stored as NaN.
    """
    returns = np.full((len(shorts), len(longs)), np.nan)
    best_return = float("-inf")
    best_params = (shorts[0], longs[-1])

    for i, s in enumerate(shorts):
        for j, l in enumerate(longs):
            if s >= l or len(candles) <= l:
                continue
            strategy = SmaCrossover(symbol, short_window=s, long_window=l)
            result = Engine(strategy, cost_model, cash).run(candles)
            r = compute_metrics(result.equity_curve).total_return_pct
            returns[i, j] = r
            if r > best_return:
                best_return, best_params = r, (s, l)

    return SensitivityResult(
        shorts=shorts, longs=longs, returns=returns,
        best_params=best_params, best_return=best_return,
    )


def plot_heatmap(result: SensitivityResult, title: str, output_path) -> None:
    """Render the sensitivity grid as a dark-themed heatmap PNG."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import TwoSlopeNorm

    BG, TEXT, MUTED, GRID = "#070b16", "#d7e0ef", "#6b7f9e", "#1c2740"

    fig, ax = plt.subplots(figsize=(8, 6))
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)

    data = result.returns
    vmax = np.nanmax(np.abs(data)) if np.isfinite(data).any() else 1.0
    norm = TwoSlopeNorm(vmin=-vmax, vcenter=0, vmax=vmax)
    im = ax.imshow(data, cmap="RdYlGn", norm=norm, aspect="auto")

    ax.set_xticks(range(len(result.longs)))
    ax.set_xticklabels(result.longs, color=MUTED)
    ax.set_yticks(range(len(result.shorts)))
    ax.set_yticklabels(result.shorts, color=MUTED)
    ax.set_xlabel("long window", color=MUTED)
    ax.set_ylabel("short window", color=MUTED)
    ax.set_title(title, color=TEXT, fontsize=12, pad=12, loc="left")

    # Annotate each cell with its return.
    for i in range(len(result.shorts)):
        for j in range(len(result.longs)):
            v = data[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:.0f}", ha="center", va="center",
                        color="#111111", fontsize=8)

    cbar = fig.colorbar(im, ax=ax)
    cbar.set_label("total return %", color=MUTED)
    cbar.ax.yaxis.set_tick_params(color=MUTED)
    plt.setp(cbar.ax.get_yticklabels(), color=MUTED)

    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=130, facecolor=BG, bbox_inches="tight")
    plt.close(fig)