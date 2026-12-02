"""Plot the complementary-pair resolution (Vibrio in V1-V2, Listeria in V3-V4).

Shows, for the `complementary` community at depth 1000 (seed 0), how each
method splits the two ambiguous pairs against the truth.
"""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PAIRS = [
    ("Vibrio_parahaemolyticus", "Vibrio_antiquarius", "Vibrio pair"),
    ("Listeria_innocua", "Listeria_monocytogenes", "Listeria pair"),
]
METHODS = ["V1-V2", "V3-V4", "average", "guided"]


def main() -> int:
    pred = pd.read_csv("results/benchmark/predictions.tsv", sep="\t")
    truth = pd.read_csv("results/benchmark/truth.tsv", sep="\t")
    t = truth[truth.community == "complementary"].set_index("species")["abundance"]

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6), sharey=True)
    for ax, (sp1, sp2, title) in zip(axes, PAIRS):
        truth_vals = [t[sp1], t[sp2]]
        x = np.arange(len(METHODS) + 1)
        width = 0.35
        # truth bar
        ax.bar(0 - width / 2, truth_vals[0], width, label=sp1, color="0.4")
        ax.bar(0 + width / 2, truth_vals[1], width, label=sp2, color="0.7")
        for i, m in enumerate(METHODS, start=1):
            p = pred[(pred.community == "complementary") & (pred.depth == 1000)
                     & (pred.seed == 0) & (pred.method == m)].set_index("species")["abundance"]
            ax.bar(i - width / 2, p.get(sp1, 0), width, color="0.4")
            ax.bar(i + width / 2, p.get(sp2, 0), width, color="0.7")
        ax.set_xticks(x)
        ax.set_xticklabels(["truth"] + METHODS, rotation=30)
        ax.set_title(title)
        ax.set_ylabel("relative abundance")
    axes[0].legend(loc="upper right", fontsize=8)
    fig.suptitle("Complementary-pair resolution (depth 1000, seed 0)")
    fig.tight_layout()
    fig.savefig("results/benchmark/complementary.png", dpi=150)
    print("wrote results/benchmark/complementary.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
