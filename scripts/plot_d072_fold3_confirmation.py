#!/usr/bin/env python3
"""Plot measured duration skew from the verified D072 aggregate export."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def render(table, destination):
    with table.open(encoding="utf-8", newline="") as stream:
        data = {(int(r["fold"]), int(r["seed"]), r["variant"]): float(r["adjusted_skewness"])
                for r in csv.DictReader(stream)}
    points = [(fold, seed) for fold in (2, 3) for seed in (20261205, 20261206)]
    if set(data) != {(f, s, v) for f, s in points for v in ("original", "log")}:
        raise ValueError("Expected both fixed seeds for each fold and variant")
    destination.mkdir(exist_ok=False)
    fig, ax = plt.subplots(figsize=(7.4, 4.2), layout="constrained")
    for variant, label, offset, color in (("original", "Original duration", -0.18, "#305c89"),
                                          ("log", "LOG-DURATION", 0.18, "#b85331")):
        values = [data[f, s, variant] for f, s in points]
        bars = ax.bar([i + offset for i in range(len(points))], values, width=.32, label=label, color=color)
        ax.bar_label(bars, fmt="%.2f", padding=3, fontsize=9)
    ax.set_xticks(range(len(points)), [f"Fold {fold}\n{seed}" for fold, seed in points])
    ax.set_ylim(0, 83)
    ax.set_title("Duration skew in paired fit samples")
    ax.set_ylabel("Adjusted Fisher–Pearson skewness")
    ax.legend(loc="upper left", frameon=False, ncol=2)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=.2)
    ax.set_axisbelow(True)
    for suffix in ("png", "pdf", "svg"):
        fig.savefig(destination / f"d072_paired_duration_skew.{suffix}", dpi=320)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    render(args.table, args.output)
