"""Train region-specific Naive Bayes classifiers and predict community profiles.

For each region a k-mer (k=8) multinomial Naive Bayes model is trained on the
reference fragments. Every simulated read is then scored to a full posterior
distribution over the reference species (soft classification). Profiles are
aggregated per method:

  V1-V2 / V3-V4 (soft)   mean posterior over all N reads of one region
  V1-V2 / V3-V4 (hard)   mean one-hot argmax over all N reads of one region
  average (soft)         mean of the two single-region soft profiles
  ensemble (soft)        mean posterior over the nested N/2 + N/2 subsets

The ensemble is the proposed method: it pools the predicted profile
distributions of the two region-specific Naive Bayes models at an equal total
observation budget.

Outputs (under results/benchmark/):
  predictions.tsv   community, depth, seed, method, species, abundance
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from common import read_fasta

K = 8
VOCAB = 4 ** K
ALPHA = 1.0  # Laplace smoothing (matches sklearn MultinomialNB default)
REGIONS = ["V1-V2", "V3-V4"]


def encode(seq: str) -> np.ndarray:
    base = {"A": 0, "C": 1, "G": 2, "T": 3}
    return np.array([base[c] for c in seq.upper() if c in base], dtype=np.int8)


def kmer_hashes(batch: np.ndarray, k: int = K) -> np.ndarray:
    """Encode every k-mer of a (n, L) int8 batch as a base-4 integer."""
    powers = 4 ** np.arange(k - 1, -1, -1, dtype=np.int64)
    view = sliding_window_view(batch, k, axis=1)
    return (view.astype(np.int64) @ powers).astype(np.int32)


def train(reference_fasta: str) -> tuple[dict[str, np.ndarray], list[str]]:
    """Return {region: log P(k-mer | species)} and the species list."""
    ref: dict[str, dict[str, np.ndarray]] = {r: {} for r in REGIONS}
    for header, seq in read_fasta(reference_fasta):
        species, region = header.split("|")
        ref[region][species] = encode(seq)
    species = sorted(ref[REGIONS[0]].keys())

    log_p = {}
    for region in REGIONS:
        counts = np.zeros((VOCAB, len(species)), dtype=np.float32)
        for j, sp in enumerate(species):
            h = kmer_hashes(ref[region][sp][None, :])[0]
            np.add.at(counts[:, j], h, 1)
        colsum = counts.sum(axis=0)
        # P(k|t) = (count + alpha) / (colsum + alpha * V)
        log_p[region] = np.log((counts + ALPHA) / (colsum + ALPHA * VOCAB)).astype(np.float32)
    return log_p, species


def log_likelihood(log_p: np.ndarray, hashes: np.ndarray) -> np.ndarray:
    """Return log P(k-mers | species) (n, n_species) for a batch of hashes."""
    gathered = log_p[hashes]  # (n, M, n_species)
    return gathered.sum(axis=1)  # (n, n_species), uniform prior


def softmax(logits: np.ndarray) -> np.ndarray:
    logits = logits - logits.max(axis=1, keepdims=True)
    e = np.exp(logits)
    return e / e.sum(axis=1, keepdims=True)


def guided_profile(log_lik: np.ndarray, v12: np.ndarray, v34: np.ndarray,
                   n_iter: int = 20) -> np.ndarray:
    """Iteratively refine the community profile using the association between
    the two regions (guided partitioning).

    Each region's reads are re-scored with the current combined profile as a
    prior, so a region that cannot resolve a pair of taxa (identical k-mers)
    inherits the other region's split for that pair. Returns the converged
    combined profile.
    """
    eps = 1e-12
    theta_a = softmax(log_lik[v12]).mean(axis=0)
    theta_b = softmax(log_lik[v34]).mean(axis=0)
    theta = (theta_a + theta_b) / 2
    for _ in range(n_iter):
        log_prior = np.log(theta + eps)
        theta_a = softmax(log_lik[v12] + log_prior).mean(axis=0)
        theta_b = softmax(log_lik[v34] + log_prior).mean(axis=0)
        theta = (theta_a + theta_b) / 2
    return theta


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reference", default="results/reference/reference.fasta")
    ap.add_argument("--reads", default="results/benchmark/reads.npz")
    ap.add_argument("--outdir", default="results/benchmark")
    args = ap.parse_args()

    outdir = Path(args.outdir)
    log_p, species = train(args.reference)
    n_species = len(species)

    data = np.load(args.reads)
    reads = data["reads"]  # (n, max_len) int8, -1 padding
    lengths = data["lengths"]
    labels = data["labels"]
    meta = np.loadtxt(outdir / "reads.tsv", dtype=str, delimiter="\t",
                      skiprows=1)
    # meta columns: read_id, community, region, depth, seed, species
    community = meta[:, 1]
    region = meta[:, 2]
    depth = meta[:, 3].astype(int)
    seed = meta[:, 4].astype(int)

    # Score every read to a log-likelihood. Group by (region, length) and
    # process in chunks so the gathered (n, M, n_species) array stays small.
    n_reads = len(reads)
    log_lik = np.zeros((n_reads, n_species), dtype=np.float32)
    CHUNK = 2000
    for reg in REGIONS:
        for L in np.unique(lengths[region == reg]):
            idx = np.where((region == reg) & (lengths == L))[0]
            lp = log_p[reg]
            for start in range(0, len(idx), CHUNK):
                chunk = idx[start:start + CHUNK]
                hashes = kmer_hashes(reads[chunk, :L])
                log_lik[chunk] = log_likelihood(lp, hashes)

    post = softmax(log_lik)
    hard = np.zeros_like(post)
    hard[np.arange(n_reads), post.argmax(axis=1)] = 1.0

    # Aggregate profiles per (community, depth, seed, method).
    rows = []
    for comm in np.unique(community):
        for d in sorted(np.unique(depth)):
            for s in sorted(np.unique(seed)):
                sel = (community == comm) & (depth == d) & (seed == s)
                v12 = sel & (region == "V1-V2")
                v34 = sel & (region == "V3-V4")
                # nested N/2 subsets for the equal-budget combined arm
                v12_half = np.zeros(n_reads, dtype=bool)
                v34_half = np.zeros(n_reads, dtype=bool)
                i12 = np.where(v12)[0]
                i34 = np.where(v34)[0]
                v12_half[i12[: len(i12) // 2]] = True
                v34_half[i34[: len(i34) // 2]] = True

                p12 = post[v12].mean(axis=0)
                p34 = post[v34].mean(axis=0)
                prof = {
                    "V1-V2": p12,
                    "V3-V4": p34,
                    "V1-V2_hard": hard[v12].mean(axis=0),
                    "V3-V4_hard": hard[v34].mean(axis=0),
                    "average": (p12 + p34) / 2,
                    "ensemble": post[v12 | v34].mean(axis=0),
                    "ensemble_equal": post[v12_half | v34_half].mean(axis=0),
                    "guided": guided_profile(log_lik, v12, v34),
                }
                for method, p in prof.items():
                    for j, sp in enumerate(species):
                        rows.append((comm, d, s, method, sp, p[j]))

    with open(outdir / "predictions.tsv", "w") as fh:
        fh.write("community\tdepth\tseed\tmethod\tspecies\tabundance\n")
        for comm, d, s, method, sp, a in rows:
            fh.write(f"{comm}\t{d}\t{s}\t{method}\t{sp}\t{a:.8f}\n")

    print(f"trained {len(species)} species, scored {n_reads} reads")
    print(f"wrote {outdir / 'predictions.tsv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
