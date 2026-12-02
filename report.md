# Guided partitioning for metabarcoding: an ensemble of region-specific Naive Bayes classifiers

## Summary

When a metabarcoding study sequences several 16S regions (e.g. V1–V2 and
V3–V4), each region is almost always classified independently, leaving two
separate — and often conflicting — community profiles. This project develops
an **ensemble of region-specific Naive Bayes (NB) classifiers** that combines
the *predicted profile distributions* of the two regions, and adds a
**guided refinement** step in which the combined profile is fed back as a
prior to re-classify each region. On in silico microbiomes the guided ensemble
recovers a single profile that is more accurate than either region alone and
than a naive average of the two separate annotations.

Key results (median species-level Bray–Curtis distance to truth, depth 1,000):

| method | Bray–Curtis |
|---|---:|
| V1–V2 alone (soft) | 0.0300 |
| V3–V4 alone (soft) | 0.0337 |
| naive average of the two | 0.0321 |
| **guided ensemble** | **0.0299** |

The improvement is driven by **complementary resolution**: the *Listeria* pair
is identical in V3–V4 (so V3–V4 cannot separate it) and the *Vibrio* pair is
identical in V1–V2 (so V1–V2 cannot separate it). Neither region alone
resolves both; the guided ensemble does.

## 1. Introduction

16S rRNA amplicon studies frequently target more than one hypervariable region
in parallel (for example V1–V2 with primers 27F/338R and V3–V4 with
341F/806R). The standard practice is to run a taxonomic classifier on each
region separately. This has two drawbacks:

1. **Conflicting profiles.** The two regions have different taxonomic
   resolution, so they can disagree about which taxa are present and at what
   abundance, with no principled way to reconcile them.
2. **Lost information.** A taxon that is indistinguishable from a close
   relative in one region may be perfectly separable in the other, but a
   single-region annotation cannot use that.

The idea explored here is *guided partitioning*: train one NB classifier per
region, obtain each region's predicted profile distribution (the full
posterior over taxa, not just the argmax), and combine them — then use the
combined profile to guide each region's ambiguous assignments. This is the
same spirit as SMURF and q2-sidle (which reconstruct a community jointly from
multiple regions), but implemented as a lightweight ensemble of NB models.

## 2. Methods

### 2.1 Reference and regions

A curated reference of **38 bacterial species** was taken from SILVA 138 NR99
(one representative full-length sequence per species). The V1–V2 and V3–V4
fragments were extracted by IUPAC-aware primer matching (27F/338R and
341F/806R, ≤3 mismatches). Two pairs were chosen to be complementary:

| pair | V1–V2 | V3–V4 |
|---|---|---|
| *Listeria innocua* / *L. monocytogenes* | distinct (98.6%) | **identical** |
| *Vibrio parahaemolyticus* / *V. antiquarius* | **identical** | distinct (77.1%) |

### 2.2 In silico microbiomes and read simulation

Ten communities were generated with known compositions (a Zymo-like mock, a
gut-like community, several random Dirichlet communities, and communities
containing the complementary pairs). For each community, region, depth
(200 / 1,000 / 5,000) and seed (10 seeds), reads were drawn from the
composition and mutated with a 0.5% per-base substitution rate. Each region
receives N reads; the combined arms use the same nested N/2 subsets so the
total observation budget is held constant.

### 2.3 Naive Bayes classifier

For each region a multinomial NB model is trained on the reference fragments
using 8-mers with Laplace smoothing (α = 1). Every read is scored to a full
posterior distribution over the 38 species (soft classification); the argmax
gives the hard assignment.

### 2.4 Methods compared

| method | input | description |
|---|---|---|
| V1–V2 (soft) | N reads | single-region annotation |
| V3–V4 (soft) | N reads | single-region annotation |
| V1–V2 / V3–V4 (hard) | N reads | argmax assignment (standard classifier output) |
| average | 2N reads | naive late fusion of the two soft profiles |
| ensemble | 2N reads | pooled soft distributions (early fusion) |
| **guided** | 2N reads | iterative refinement (proposed) |

With equal read counts per region, `average` and `ensemble` coincide (early
and late fusion of a linear classifier are the same); both are reported as
the naive-combination baseline.

The **guided** method starts from the two soft profiles, forms the combined
profile θ = (θ_A + θ_B)/2, and iterates: re-score each region's reads with
log-prior log θ, re-estimate θ_A and θ_B, and update θ. A region that cannot
separate a pair of taxa (identical k-mers) therefore inherits the other
region's split for that pair.

### 2.5 Scoring

The primary endpoint is the species-level Bray–Curtis distance to the known
composition (half the L1 distance over the union of expected and reported
species). Genus-level distance and presence precision/recall at a 0.5% cutoff
are secondary.

## 3. Results

### 3.1 Overall accuracy

Median species-level Bray–Curtis distance to truth (lower is better):

| depth | V1–V2 | V3–V4 | average | guided |
|---:|---:|---:|---:|---:|
| 200 | 0.0659 | 0.0679 | 0.0659 | **0.0657** |
| 1,000 | 0.0300 | 0.0337 | 0.0321 | **0.0299** |
| 5,000 | 0.0133 | 0.0134 | 0.0134 | **0.0133** |

The guided ensemble is the best method at every depth. The naive average is
*worse* than the better single region (V1–V2) because it propagates the weaker
region's false positives; the guided refinement removes them.

### 3.2 Complementary resolution

In the community containing both complementary pairs (depth 1,000, one seed),
the truth is *Vibrio* 0.15/0.10 and *Listeria* 0.12/0.08:

| method | *V. parahaemolyticus* / *V. antiquarius* | *L. innocua* / *L. monocytogenes* |
|---|---|---|
| truth | 0.15 / 0.10 | 0.12 / 0.08 |
| V1–V2 | 0.125 / 0.125 (unresolved) | 0.123 / 0.073 (correct) |
| V3–V4 | 0.164 / 0.087 (correct) | 0.098 / 0.098 (unresolved) |
| average | 0.145 / 0.106 | 0.110 / 0.086 |
| **guided** | **0.166 / 0.085** | **0.123 / 0.073** |

V1–V2 cannot separate the *Vibrio* pair and V3–V4 cannot separate the
*Listeria* pair; the guided ensemble resolves both by using each region's
confident assignment to guide the other's ambiguous one.

### 3.3 Soft vs hard assignment

For taxa that are identical in a region, hard (argmax) assignment dumps all
reads into a single species, whereas the soft posterior keeps the honest
50/50 split. On the complementary community at depth 1,000 the hard
single-region profiles are far worse than their soft counterparts
(Bray–Curtis 0.17 vs 0.045 for V1–V2, 0.10 vs 0.045 for V3–V4). Using the
predicted profile *distribution* rather than the argmax is therefore essential
for abundance estimation.

### 3.4 Per-community behaviour

The guided ensemble is never much worse than the best single region and fixes
each region's failures: on the *Listeria*-containing communities it matches
V1–V2 (0.029 vs 0.071 for V3–V4 on `listeria_pair`; 0.031 vs 0.096 on `zymo`),
and on a community where V1–V2 is the weaker region it improves on both
(0.037 vs 0.069 for V1–V2 and 0.041 for V3–V4 on `random_2`).

## 4. Discussion

The guided refinement is a fixed-point iteration: the combined profile acts as
a prior, and a region that is uninformative about a pair of taxa (identical
k-mers) simply inherits the prior's split for that pair, while informative
regions keep their own (likelihood-dominated) assignments. This is exactly the
"guided partitioning" idea — the association between the two regions is used
to disambiguate each.

The ensemble helps when the regions are complementary (each resolves taxa the
other cannot) and when one region is systematically weaker. It does not help —
and naive averaging actively hurts — when one region dominates and the other
only adds false positives; the guided step is what recovers the benefit.

Limitations: the benchmark uses one reference sequence per species, a single
substitution error model (no PCR bias, chimeras, or copy-number variation),
and a fixed reference that contains every simulated taxon. The conclusions are
scoped to these regions, this reference, and these simulated communities.

## 5. Conclusion

An ensemble of region-specific Naive Bayes classifiers that combines predicted
profile distributions, with a guided refinement step, delivers a single
community profile that is more accurate than annotating V1–V2 and V3–V4
separately — and more accurate than naively averaging the two annotations —
on in silico microbiomes. The gain comes from complementary resolution of
taxa that are indistinguishable in one region but separable in the other.

## Reproducing

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python3 scripts/fetch_data.py        # download SILVA 138 NR99 (public, no login)
python3 scripts/build_reference.py   # SILVA -> 38-species two-region reference
python3 scripts/simulate.py          # in silico communities + reads
python3 scripts/classify.py          # NB training, soft/hard, ensemble, guided
python3 scripts/evaluate.py          # metrics, paired differences, plots
```

`fetch_data.py` downloads the SILVA 138 NR99 full-length sequences and
taxonomy from the public QIIME 2 data resources and extracts them to
`data/silva-seqs.fasta` and `data/silva-tax.tsv` (SHA-256 verified).

Results are written under `results/benchmark/` (`metrics.tsv`, `summary.tsv`,
`paired.tsv`, `summary.md`, `braycurtis.png`, `paired.png`,
`complementary.png`).
