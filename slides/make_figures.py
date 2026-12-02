"""Generate slide-optimized versions of the result figures (larger fonts).

Reuses the benchmark outputs under ``results/benchmark/`` and writes larger,
deck-friendly PNGs to ``slides/figures/`` without touching the report figures.
Run from the repository root:

    python3 slides/make_figures.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams.update({
    "font.size": 14,
    "axes.titlesize": 15,
    "axes.labelsize": 14,
    "xtick.labelsize": 13,
    "ytick.labelsize": 13,
    "legend.fontsize": 11,
})

BENCH = Path("results/benchmark")
OUT = Path("slides/figures")

PAIRS = [
    ("Vibrio_parahaemolyticus", "Vibrio_antiquarius", "Vibrio pair"),
    ("Listeria_innocua", "Listeria_monocytogenes", "Listeria pair"),
]
METHODS = ["V1-V2", "V3-V4", "average", "guided"]
BASELINES = ["V1-V2", "V3-V4", "V1-V2_hard", "V3-V4_hard", "average", "ensemble"]


def complementary() -> None:
    pred = pd.read_csv(BENCH / "predictions.tsv", sep="\t")
    truth = pd.read_csv(BENCH / "truth.tsv", sep="\t")
    t = truth[truth.community == "complementary"].set_index("species")["abundance"]

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.5), sharey=True)
    for ax, (sp1, sp2, title) in zip(axes, PAIRS):
        x = np.arange(len(METHODS) + 1)
        w = 0.38
        ax.bar(0 - w / 2, t[sp1], w, label=sp1.replace("_", " "), color="#3b3b3b")
        ax.bar(0 + w / 2, t[sp2], w, label=sp2.replace("_", " "), color="#b0b0b0")
        for i, m in enumerate(METHODS, start=1):
            p = pred[(pred.community == "complementary") & (pred.depth == 1000)
                     & (pred.seed == 0) & (pred.method == m)].set_index("species")["abundance"]
            ax.bar(i - w / 2, p.get(sp1, 0), w, color="#3b3b3b")
            ax.bar(i + w / 2, p.get(sp2, 0), w, color="#b0b0b0")
        ax.set_xticks(x)
        ax.set_xticklabels(["truth"] + METHODS, rotation=20, ha="right")
        ax.set_title(title)
        ax.grid(axis="y", alpha=0.25)
    axes[0].set_ylabel("relative abundance")
    axes[0].legend(loc="upper right", fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / "complementary-slide.png", dpi=160)
    plt.close(fig)


def paired() -> None:
    m = pd.read_csv(BENCH / "metrics.tsv", sep="\t")
    piv = m.pivot_table(index=["community", "depth", "seed"],
                        columns="method", values="bray_curtis_species")
    data = [(piv["guided"] - piv[b]).values for b in BASELINES]

    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    ax.boxplot(data, tick_labels=BASELINES, showfliers=False)
    ax.axhline(0, color="grey", lw=0.9, ls="--")
    ax.set_ylabel("guided − baseline (Bray–Curtis)")
    ax.tick_params(axis="x", rotation=30)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUT / "paired-slide.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    complementary()
    paired()
    print("wrote slides/figures/complementary-slide.png, slides/figures/paired-slide.png")
