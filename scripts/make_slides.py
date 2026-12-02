"""Generate clean, presentation-ready plots for the slide deck.

Produces a focused "headline" bar chart (median Bray-Curtis at depth 1,000 for
the four key methods) used on the results slide. The complementary-pair figure
is produced by plot_complementary.py.
"""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

METHODS = ["V1-V2", "V3-V4", "average", "guided"]
LABELS = ["V1–V2\nalone", "V3–V4\nalone", "naive\naverage", "guided\nensemble"]
COLORS = ["#9e9e9e", "#9e9e9e", "#9e9e9e", "#c62828"]


def main() -> int:
    metrics = pd.read_csv("results/benchmark/metrics.tsv", sep="\t")
    d = metrics[metrics.depth == 1000]
    med = d.groupby("method")["bray_curtis_species"].median()
    vals = [med[m] for m in METHODS]

    fig, ax = plt.subplots(figsize=(6.2, 4.2))
    bars = ax.bar(range(len(METHODS)), vals, color=COLORS, width=0.62)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.0006, f"{v:.4f}",
                ha="center", va="bottom", fontsize=11)
    ax.set_xticks(range(len(METHODS)))
    ax.set_xticklabels(LABELS, fontsize=10)
    ax.set_ylabel("median Bray–Curtis distance to truth", fontsize=10)
    ax.set_title("Depth 1,000 — the guided ensemble is most accurate",
                 fontsize=12)
    ax.set_ylim(0, max(vals) * 1.18)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig("results/benchmark/slide_headline.png", dpi=150)
    print("wrote results/benchmark/slide_headline.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
