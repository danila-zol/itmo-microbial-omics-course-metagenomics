"""Generate in silico microbiomes and simulated amplicon reads.

Each synthetic community has a known species composition (the scoring truth).
For every community, region, seed and depth we draw reads without replacement
from a cached finite population so that the single-region arms and the
combined arms share exactly the same observations (single region uses all N,
the ensemble uses the first N/2 of each region).

Reads are generated with a per-base substitution error and stored as
numpy arrays of 2-bit encoded bases (A=0, C=1, G=2, T=3) so the classifier
can extract k-mers with a rolling hash.

Outputs (under results/benchmark/):
  truth.tsv        community, species, abundance
  reads.npz        encoded reads + per-read species labels + lengths
  reads.tsv        read index -> community, region, seed, depth, species
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from common import read_fasta

REGIONS = ["V1-V2", "V3-V4"]
DEPTHS = [200, 1000, 5000]
N_SEEDS = 10
ERROR_RATE = 0.005  # per-base substitution probability

BASE_TO_INT = {"A": 0, "C": 1, "G": 2, "T": 3}
INT_TO_BASE = "ACGT"


def encode(seq: str) -> np.ndarray:
    return np.array([BASE_TO_INT[c] for c in seq.upper() if c in BASE_TO_INT],
                    dtype=np.int8)


def load_reference(reference_fasta: str) -> dict[str, dict[str, np.ndarray]]:
    """Return {region: {species: encoded sequence}}."""
    ref: dict[str, dict[str, np.ndarray]] = {r: {} for r in REGIONS}
    for header, seq in read_fasta(reference_fasta):
        species, region = header.split("|")
        ref[region][species] = encode(seq)
    return ref


def build_compositions(species: list[str], rng: np.random.Generator) -> dict[str, np.ndarray]:
    """Return {community: abundance vector over ``species``}."""
    idx = {s: i for i, s in enumerate(species)}
    comps: dict[str, np.ndarray] = {}

    def set_comp(name: str, weights: dict[str, float]) -> None:
        v = np.zeros(len(species))
        for sp, w in weights.items():
            v[idx[sp]] = w
        comps[name] = v / v.sum()

    # Zymo-like mock (8 species, published 16S proportions).
    set_comp("zymo", {
        "Pseudomonas_aeruginosa": 0.042, "Escherichia_coli": 0.101,
        "Salmonella_enterica": 0.104, "Lactobacillus_fermentum": 0.184,
        "Enterococcus_faecalis": 0.099, "Staphylococcus_aureus": 0.155,
        "Listeria_monocytogenes": 0.141, "Bacillus_subtilis": 0.174,
    })

    # Listeria pair: identical in V3-V4, separable in V1-V2.
    set_comp("listeria_pair", {
        "Listeria_innocua": 0.30, "Listeria_monocytogenes": 0.20,
        "Bacillus_subtilis": 0.15, "Staphylococcus_aureus": 0.10,
        "Escherichia_coli": 0.10, "Pseudomonas_aeruginosa": 0.05,
        "Enterococcus_faecalis": 0.05, "Bacteroides_fragilis": 0.05,
    })

    # Complementary pairs: Listeria (identical in V3-V4) and Vibrio
    # (identical in V1-V2). Neither region alone resolves both.
    set_comp("complementary", {
        "Vibrio_parahaemolyticus": 0.15, "Vibrio_antiquarius": 0.10,
        "Listeria_innocua": 0.12, "Listeria_monocytogenes": 0.08,
        "Escherichia_coli": 0.15, "Bacillus_subtilis": 0.15,
        "Bacteroides_fragilis": 0.15, "Staphylococcus_aureus": 0.10,
    })

    # Enterococcus pair: near-identical in V3-V4.
    set_comp("enterococcus_pair", {
        "Enterococcus_faecium": 0.25, "Enterococcus_hirae": 0.20,
        "Enterococcus_faecalis": 0.15, "Staphylococcus_aureus": 0.10,
        "Lactobacillus_plantarum": 0.10, "Clostridium_perfringens": 0.10,
        "Bacteroides_thetaiotaomicron": 0.10,
    })

    # Staphylococcus pair: near-identical in V3-V4.
    set_comp("staph_pair", {
        "Staphylococcus_aureus": 0.25, "Staphylococcus_warneri": 0.20,
        "Staphylococcus_epidermidis": 0.15, "Bacillus_cereus": 0.10,
        "Streptococcus_pneumoniae": 0.10, "Pseudomonas_putida": 0.10,
        "Akkermansia_muciniphila": 0.10,
    })

    # Gut-like community.
    set_comp("gut", {
        "Bacteroides_fragilis": 0.20, "Bacteroides_thetaiotaomicron": 0.12,
        "Faecalibacterium_prausnitzii": 0.15, "Blautia_obeum": 0.10,
        "Roseburia_intestinalis": 0.08, "Akkermansia_muciniphila": 0.08,
        "Bifidobacterium_longum": 0.07, "Prevotella_copri": 0.06,
        "Escherichia_coli": 0.05, "Clostridium_perfringens": 0.04,
        "Parabacteroides_distasonis": 0.03, "Alistipes_finegoldii": 0.02,
    })

    # Random Dirichlet communities over random subsets.
    pool = [s for s in species if s not in ("Listeria_innocua",)]
    for i in range(4):
        n = int(rng.integers(6, 13))
        subset = rng.choice(pool, size=n, replace=False)
        alpha = rng.uniform(0.5, 2.0, size=n)
        w = rng.dirichlet(alpha)
        v = np.zeros(len(species))
        for s, wi in zip(subset, w):
            v[idx[s]] = wi
        comps[f"random_{i}"] = v

    return comps


def mutate(seq: np.ndarray, rng: np.random.Generator, rate: float) -> np.ndarray:
    """Return a copy of ``seq`` with per-base substitutions at ``rate``."""
    out = seq.copy()
    mask = rng.random(len(seq)) < rate
    if mask.any():
        # New base differs from the original.
        new = rng.integers(0, 4, size=mask.sum())
        orig = out[mask]
        new = (orig + 1 + new) % 4  # never equal to original
        out[mask] = new
    return out


def simulate_region(seqs: dict[str, np.ndarray], species: list[str],
                    comp: np.ndarray, n_reads: int,
                    rng: np.random.Generator) -> tuple[list[np.ndarray], np.ndarray]:
    """Draw ``n_reads`` reads from composition ``comp`` for one region."""
    labels = rng.choice(len(species), size=n_reads, p=comp)
    reads = []
    for s in labels:
        reads.append(mutate(seqs[species[s]], rng, ERROR_RATE))
    return reads, labels


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reference", default="results/reference/reference.fasta")
    ap.add_argument("--outdir", default="results/benchmark")
    ap.add_argument("--seed", type=int, default=20261202)
    args = ap.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    ref = load_reference(args.reference)
    species = sorted(ref[REGIONS[0]].keys())
    rng = np.random.default_rng(args.seed)
    comps = build_compositions(species, rng)

    # Write truth.
    with open(outdir / "truth.tsv", "w") as fh:
        fh.write("community\tspecies\tabundance\n")
        for name, v in comps.items():
            for s, a in zip(species, v):
                if a > 0:
                    fh.write(f"{name}\t{s}\t{a:.6f}\n")

    # Simulate reads. Store per-read metadata and encoded sequences.
    meta_rows = []
    read_arrays = []
    read_labels = []
    read_lengths = []
    read_id = 0
    for name, comp in comps.items():
        for region in REGIONS:
            for depth in DEPTHS:
                for seed in range(N_SEEDS):
                    r = np.random.default_rng(args.seed + seed + 1)
                    reads, labels = simulate_region(
                        ref[region], species, comp, depth, r)
                    for rd, lab in zip(reads, labels):
                        read_arrays.append(rd)
                        read_labels.append(lab)
                        read_lengths.append(len(rd))
                        meta_rows.append((read_id, name, region, depth, seed,
                                          species[lab]))
                        read_id += 1

    # Save reads as a single padded int8 array plus lengths.
    max_len = max(read_lengths)
    padded = np.full((len(read_arrays), max_len), -1, dtype=np.int8)
    for i, rd in enumerate(read_arrays):
        padded[i, :len(rd)] = rd

    np.savez_compressed(
        outdir / "reads.npz",
        reads=padded, lengths=np.array(read_lengths, dtype=np.int32),
        labels=np.array(read_labels, dtype=np.int32),
        species=np.array(species),
    )

    with open(outdir / "reads.tsv", "w") as fh:
        fh.write("read_id\tcommunity\tregion\tdepth\tseed\tspecies\n")
        for rid, name, region, depth, seed, sp in meta_rows:
            fh.write(f"{rid}\t{name}\t{region}\t{depth}\t{seed}\t{sp}\n")

    n_reads = len(read_arrays)
    print(f"{len(comps)} communities, {len(species)} species, "
          f"{n_reads} reads simulated")
    print(f"wrote {outdir / 'truth.tsv'}, {outdir / 'reads.npz'}, "
          f"{outdir / 'reads.tsv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
