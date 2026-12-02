"""Score the benchmark and compare the ensemble against separate annotation.

Computes species- and genus-level Bray-Curtis distance to the known truth,
presence precision/recall at a 0.5% cutoff, and paired differences of the
ensemble against each baseline. Writes metrics tables, a summary, and plots.

Outputs (under results/benchmark/):
  metrics.tsv        one row per community/depth/seed/method
  summary.tsv        medians across seeds and communities
  paired.tsv         ensemble minus baseline, per community/depth/seed
  summary.md         human-readable interpretation
  braycurtis.png     box plot of Bray-Curtis by method and depth
  paired.png         paired changes of the ensemble vs baselines
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

METHODS = ["V1-V2", "V3-V4", "V1-V2_hard", "V3-V4_hard",
           "average", "ensemble", "ensemble_equal", "guided"]
BASELINES = ["V1-V2", "V3-V4", "V1-V2_hard", "V3-V4_hard",
             "average", "ensemble"]


def bray_curtis(p: np.ndarray, q: np.ndarray) -> float:
    return 0.5 * np.abs(p - q).sum()


def load_genus_map(reference_tsv: str) -> dict[str, str]:
    df = pd.read_csv(reference_tsv, sep="\t")
    return dict(zip(df["species"], df["genus"]))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default="results/benchmark")
    ap.add_argument("--reference", default="results/reference/reference.tsv")
    args = ap.parse_args()
    outdir = Path(args.outdir)

    pred = pd.read_csv(outdir / "predictions.tsv", sep="\t")
    truth = pd.read_csv(outdir / "truth.tsv", sep="\t")
    genus_map = load_genus_map(args.reference)

    truth_wide = truth.pivot_table(index="community", columns="species",
                                   values="abundance", fill_value=0.0)
    truth_genus = truth.copy()
    truth_genus["genus"] = truth_genus["species"].map(genus_map)
    truth_genus_wide = truth_genus.pivot_table(index="community", columns="genus",
                                               values="abundance",
                                               aggfunc="sum", fill_value=0.0)

    rows = []
    for (comm, d, s, method), g in pred.groupby(
            ["community", "depth", "seed", "method"]):
        p = g.set_index("species")["abundance"]
        tv = truth_wide.loc[comm]
        allsp = tv.index.union(p.index)
        pv = p.reindex(allsp, fill_value=0.0).values
        tvv = tv.reindex(allsp, fill_value=0.0).values
        bc_species = bray_curtis(pv, tvv)

        # genus level
        pg = g.copy()
        pg["genus"] = pg["species"].map(genus_map)
        pg = pg.groupby("genus")["abundance"].sum()
        tg = truth_genus_wide.loc[comm]
        allg = tg.index.union(pg.index)
        pgv = pg.reindex(allg, fill_value=0.0).values
        tgv = tg.reindex(allg, fill_value=0.0).values
        bc_genus = bray_curtis(pgv, tgv)

        # presence precision/recall at 0.5% cutoff
        cutoff = 0.005
        pred_present = set(pv[pv >= cutoff])
        true_present = set(tvv[tvv >= cutoff])
        tp = len(pred_present & true_present)
        precision = tp / len(pred_present) if pred_present else 1.0
        recall = tp / len(true_present) if true_present else 1.0

        rows.append((comm, d, s, method, bc_species, bc_genus,
                     precision, recall))

    metrics = pd.DataFrame(rows, columns=[
        "community", "depth", "seed", "method",
        "bray_curtis_species", "bray_curtis_genus", "precision", "recall"])
    metrics.to_csv(outdir / "metrics.tsv", sep="\t", index=False)

    # Summary: median across seeds, then median across communities.
    per_seed = metrics.groupby(["community", "depth", "method"])[
        "bray_curtis_species"].median().reset_index()
    summary = per_seed.groupby(["depth", "method"])[
        "bray_curtis_species"].median().unstack()
    summary.to_csv(outdir / "summary.tsv", sep="\t")

    # Paired differences: guided minus baseline.
    piv = metrics.pivot_table(index=["community", "depth", "seed"],
                              columns="method",
                              values="bray_curtis_species")
    paired_rows = []
    for base in BASELINES:
        diff = piv["guided"] - piv[base]
        for (comm, d, s), v in diff.items():
            paired_rows.append((comm, d, s, base, v))
    paired = pd.DataFrame(paired_rows, columns=[
        "community", "depth", "seed", "baseline", "guided_minus_baseline"])
    paired.to_csv(outdir / "paired.tsv", sep="\t", index=False)

    # ---- plots ----
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9, 4.5))
    order = METHODS
    data = [metrics[metrics.method == m]["bray_curtis_species"].values
            for m in order]
    ax.boxplot(data, tick_labels=order, showfliers=False)
    ax.set_ylabel("Bray-Curtis distance to truth (species)")
    ax.set_title("Community profile accuracy by method (all depths)")
    ax.tick_params(axis="x", rotation=30)
    fig.tight_layout()
    fig.savefig(outdir / "braycurtis.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    for i, base in enumerate(BASELINES):
        vals = paired[paired.baseline == base]["guided_minus_baseline"]
        ax.boxplot([vals.values], positions=[i], widths=0.6, showfliers=False)
    ax.axhline(0, color="grey", lw=0.8, ls="--")
    ax.set_xticks(range(len(BASELINES)))
    ax.set_xticklabels(BASELINES, rotation=30)
    ax.set_ylabel("guided - baseline (Bray-Curtis)")
    ax.set_title("Guided ensemble vs baselines (negative = guided better)")
    fig.tight_layout()
    fig.savefig(outdir / "paired.png", dpi=150)
    plt.close(fig)

    # ---- summary.md ----
    lines = ["# Guided-partitioning Naive-Bayes ensemble: results\n"]
    lines.append("Median species-level Bray-Curtis distance to truth "
                 "(lower is better).\n")
    lines.append(summary.round(4).to_markdown())
    lines.append("\n## Paired changes (guided minus baseline)\n")
    psum = paired.groupby("baseline")["guided_minus_baseline"].agg(
        ["median", "mean"])
    lines.append(psum.round(5).to_markdown())
    lines.append("\nNegative values mean the guided ensemble is closer to the "
                 "truth. The median is 0 where the two methods agree on most "
                 "communities; the mean reflects the communities where the "
                 "guided ensemble fixes a region's failure.\n")
    (outdir / "summary.md").write_text("\n".join(lines) + "\n")

    print(summary.round(4).to_markdown())
    print("\nPaired (guided - baseline), median / mean:")
    print(psum.round(5).to_markdown())
    print(f"\nwrote metrics.tsv, summary.tsv, paired.tsv, summary.md, plots")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
