#!/usr/bin/env python3
"""Technical plot from aggregate paired nuisance-pilot summaries. No individual data."""
from pathlib import Path
import argparse
import csv
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter


def render(summary, output):
    with Path(summary).open(newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    if len(rows) != 4 or any(
        int(x["runs"]) != 12 or int(x["people"]) != 6 for x in rows
    ):
        raise ValueError("Need the complete four-group pilot summary")
    idx = {(r["dataset"], r["kind"]): r for r in rows}
    data = [idx[d, k] for d in ("ds003745", "rf1") for k in ("act", "ppi_seed-vs")]

    def vals(k):
        v = np.array([float(x[k]) for x in data])
        if not np.isfinite(v).all():
            raise ValueError(k)
        return v

    bg = "#ffffff"
    dark = "#152C3D"
    soft = "#41576B"
    primary = "#0B6472"
    secondary = "#983F26"
    faint = "#DDE4EA"
    with plt.rc_context(
        {
            "font.family": "DejaVu Sans",
            "font.size": 12,
            "text.color": dark,
            "axes.labelcolor": dark,
            "axes.edgecolor": faint,
            "xtick.color": soft,
            "ytick.color": soft,
        }
    ):
        fig = plt.figure(figsize=(14.5, 8.5), facecolor=bg)
        fig.text(
            0.047,
            0.93,
            "How did the simplified nuisance model perform?",
            fontsize=24,
            weight="bold",
        )
        fig.text(
            0.047,
            0.878,
            "Shared Reward   /   12 paired runs per dataset   /   6 participants per dataset, selected to span motion and design size",
            fontsize=13,
            color=soft,
        )
        fig.add_artist(plt.Line2D([0.047, 0.96], [0.839, 0.839], lw=1, color=faint))
        lefts = [0.235, 0.495, 0.755]
        panels = [
            ("Contrast SE", "Change vs. current"),
            ("Residual variance", "Change vs. current"),
            ("COPE agreement", "Spatial correlation"),
        ]
        y = np.array([3.25, 2.25, 0.9, -0.1])
        axes = [fig.add_axes([x, 0.395, 0.192, 0.31]) for x in lefts]
        for i, (ax, (title, sub)) in enumerate(zip(axes, panels)):
            fig.text(lefts[i], 0.776, title, fontsize=15, weight="bold")
            fig.text(lefts[i], 0.741, sub, fontsize=11, color=soft)
            ax.set_ylim(-0.7, 3.85)
            ax.set_yticks([])
            ax.tick_params(axis="x", length=0, pad=9, labelsize=10)
            for spine in ax.spines.values():
                spine.set_visible(False)
            ax.grid(axis="x", color=faint, lw=0.7)
            ax.set_axisbelow(True)
            ax.axhline(1.58, color=faint, lw=1)
            if i < 2:
                a = 100 * (vals(("se_ratio", "sigma2_ratio")[i]) - 1)
                lower = min(0, np.floor(a.min() / 10) * 10)
                upper = max(10, np.ceil(a.max() / 10) * 10)
                ax.set_xlim(
                    lower - 0.03 * (upper - lower), upper + 0.28 * (upper - lower)
                )
                tick = 5 if upper - lower <= 15 else (10 if upper - lower <= 40 else 20)
                ax.set_xticks(np.arange(lower, upper + 1, tick))
                ax.xaxis.set_major_formatter(FuncFormatter(lambda v, pos: f"{v:.0f}%"))
                ax.axvline(0, color=soft, lw=1.1)
                ax.barh(
                    y,
                    a,
                    height=0.38,
                    color=[secondary if v > 0 else primary for v in a],
                )
                for row, v in zip(y, a):
                    ax.annotate(
                        f"{v:+.1f}%",
                        (max(0, v), row),
                        xytext=(6, 0),
                        textcoords="offset points",
                        va="center",
                        fontsize=11,
                        weight="bold",
                    )
            else:
                a = vals("spatial_r")
                ax.set_xlim(0, 1.13)
                ax.set_xticks(
                    [0, 0.25, 0.5, 0.75, 1.0], ["0", ".25", ".50", ".75", "1"]
                )
                ax.hlines(y, 0, a, color="#A1CACF", lw=4)
                ax.scatter(a, y, s=85, c=primary, zorder=3)
                for row, v in zip(y, a):
                    ax.annotate(
                        f"{v:.2f}",
                        (v, row),
                        xytext=(9, 0),
                        textcoords="offset points",
                        va="center",
                        fontsize=11,
                        weight="bold",
                    )
        for j, h in enumerate(y):
            fy = 0.395 + 0.31 * (h + 0.7) / 4.55
            fig.text(
                0.047,
                fy,
                ("ds003745" if j == 0 else "RF1" if j == 2 else ""),
                va="center",
                fontsize=13,
                weight="bold",
            )
            fig.text(
                0.142,
                fy,
                ("Activation" if j % 2 == 0 else "VS-PPI"),
                va="center",
                color=soft,
                fontsize=12,
            )
        fig.add_artist(plt.Line2D([0.047, 0.96], [0.305, 0.305], lw=1, color=faint))
        fig.text(
            0.047, 0.253, "How to read this comparison", weight="bold", fontsize=14
        )
        for i, t in enumerate(
            [
                "Positive changes mean higher uncertainty or more residual variance. Map agreement compares the two models on the same run.",
                "Each run uses matched brain voxels. Standard errors and correlations are summarized across 22 non-neutral contrasts, then runs.",
                "Both models include motion, cosine and nonsteady-state terms. The simplified model replaces continuous FD, aCompCor and",
                "RF1 rejected TEDANA components with one indicator per additional frame above 0.5 mm. No frames were removed.",
            ]
        ):
            fig.text(0.047, 0.205 - i * 0.042, t, fontsize=11.8, color=soft)
        fig.savefig(output, dpi=170, facecolor=bg)
        plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("choose a new output path")
    render(args.summary, args.output)
