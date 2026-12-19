#!/usr/bin/env python3
"""Read aggregate A/B/C results; plot changes vs the original FEAT nuisance model."""
import argparse
import csv
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np


def load(p):
    with p.open(newline="") as h:
        rows = list(csv.DictReader(h, delimiter="\t"))
    groups = {
        (r["dataset"], r["kind"], r["arm"]): r
        for r in rows
        if r["reference"] == "current"
    }
    expected = {
        (ds, k, a)
        for ds in ("ds003745", "rf1")
        for k in ("act", "ppi_seed-vs")
        for a in (["fd05", "A"] if ds == "ds003745" else ["fd05", "A", "B", "C"])
    }
    if (
        len(rows) != 24
        or set(groups) != expected
        or any(int(r["people"]) != 6 or int(r["runs"]) != 12 for r in rows)
    ):
        raise ValueError("incomplete FD05 comparison")
    return groups


def plot(source, output):
    g = load(source)
    dark = "#142D40"
    gray = "#44596C"
    act = "#00766D"
    ppi = "#76499A"
    faint = "#DFE6EC"
    labels = {
        "fd05": "Spikes only",
        "A": "A   + aCompCor",
        "B": "B   + TEDANA",
        "C": "C   + both",
    }
    order = [("ds003745", "fd05"), ("ds003745", "A")] + [("rf1", a) for a in labels]
    fields = ["se_ratio", "sigma2_ratio"]
    with plt.rc_context(
        {
            "font.family": "DejaVu Sans",
            "font.size": 12,
            "text.color": dark,
            "xtick.color": gray,
            "ytick.color": gray,
        }
    ):
        fig = plt.figure(figsize=(14, 8.3), facecolor="white")
        fig.text(
            0.045, 0.927, "Nuisance models with FD spikes", fontsize=24, weight="bold"
        )
        fig.text(
            0.045,
            0.875,
            "Change from the original FEAT model   /   6 participants and 12 runs per dataset   /   22 contrasts",
            fontsize=13,
            color=gray,
        )
        for x, color, label in [(0.707, act, "Activation"), (0.845, ppi, "VS-PPI")]:
            fig.add_artist(
                plt.Line2D(
                    [x], [0.94], marker="o", markersize=10, color=color, ls="none"
                )
            )
            fig.text(
                x + 0.014,
                0.94,
                label,
                va="center",
                fontsize=13,
                weight="bold",
                color=color,
            )
        y = np.array([6, 5, 3.35, 2.35, 1.35, 0.35])
        for left, field, title in zip(
            [0.31, 0.66], fields, ["Contrast standard error", "Residual variance"]
        ):
            ax = fig.add_axes([left, 0.22, 0.27, 0.525])
            fig.text(left, 0.78, title, weight="bold", fontsize=15)
            values = np.array(
                [
                    [100 * (float(g[d, k, a][field]) - 1) for d, a in order]
                    for k in ("act", "ppi_seed-vs")
                ]
            )
            if not np.isfinite(values).all():
                raise ValueError("nonfinite result")
            lower = min(0, 10 * np.floor(values.min() / 10))
            upper = max(10, 10 * np.ceil(values.max() / 10))
            span = upper - lower
            ax.set_xlim(lower - 0.06 * span, upper + 0.15 * span)
            ax.set_ylim(-0.25, 6.6)
            ax.set_yticks([])
            ax.set_xticks(np.arange(lower, upper + 1, 10 if span < 55 else 20))
            ax.xaxis.set_major_formatter(FuncFormatter(lambda x, pos: f"{x:g}%"))
            ax.tick_params(axis="x", labelsize=10, length=0, pad=8)
            for s in ax.spines.values():
                s.set_visible(False)
            ax.grid(axis="x", lw=0.7, color=faint)
            ax.set_axisbelow(True)
            ax.axvline(0, color=gray, lw=1.2)
            ax.axhline(4.17, color=faint, lw=1)
            for row, offset, color in zip(values, [0.16, -0.16], [act, ppi]):
                ax.hlines(y + offset, 0, row, color=color, lw=2, alpha=0.72)
                ax.scatter(row, y + offset, c=color, s=62, zorder=4)
                for v, h in zip(row, y + offset):
                    ax.annotate(
                        f"{v:+.1f}%",
                        (max(0, v), h),
                        xytext=(8, 0),
                        textcoords="offset points",
                        va="center",
                        color=color,
                        fontsize=10,
                        weight="bold",
                    )
        for (ds, a), h in zip(order, y):
            pos = 0.22 + 0.525 * (h + 0.25) / 6.85
            if a == "fd05":
                fig.text(
                    0.045,
                    pos,
                    "RF1" if ds == "rf1" else ds,
                    weight="bold",
                    fontsize=13,
                    va="center",
                )
            fig.text(0.14, pos, labels[a], fontsize=12, va="center")
        for i, t in enumerate(
            [
                "Positive values mean greater uncertainty or residual variance. Each point summarizes paired ratios in the same voxels and runs.",
                "All variants retain motion, cosine and nonsteady terms, replace continuous FD with spikes above 0.5 mm, and use the same VS series.",
                "Single-echo ds003745 has no TEDANA components: B is identical to spikes only, and C is identical to A.",
            ]
        ):
            fig.text(0.045, 0.115 - 0.034 * i, t, fontsize=11, color=gray)
        fig.savefig(output, dpi=160)
        plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("summary", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    if args.output.exists():
        p.error("choose a new output")
    plot(args.summary, args.output)
