# Guided partitioning for metabarcoding (Naive-Bayes ensemble)

A small, self-contained benchmark that develops an **ensemble of
region-specific Naive Bayes classifiers** for combining two 16S regions
(V1–V2 and V3–V4) and shows, on in silico microbiomes, that it delivers a more
accurate community profile than annotating the regions separately.

See [report.md](report.md) for the full write-up.

## Idea

Each region gets its own k-mer Naive Bayes model. Every read is scored to a
full posterior distribution over the reference species (the *predicted profile
distribution*), and the two regions' distributions are combined. A **guided
refinement** step then feeds the combined profile back as a prior so that a
region which cannot separate a pair of taxa (identical k-mers) inherits the
other region's split. This resolves taxa that are indistinguishable in one
region but separable in the other (e.g. *Listeria* in V3–V4, *Vibrio* in
V1–V2).

## Setup

Requires Python 3.11+.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Pipeline

```bash
python3 scripts/fetch_data.py        # download SILVA 138 NR99 (public, no login)
python3 scripts/build_reference.py   # SILVA 138 -> 38-species V1-V2/V3-V4 reference
python3 scripts/simulate.py          # 10 in silico communities, reads with 0.5% error
python3 scripts/classify.py          # NB training, soft/hard, average, ensemble, guided
python3 scripts/evaluate.py          # Bray-Curtis, precision/recall, paired diffs, plots
python3 scripts/plot_complementary.py  # complementary-pair resolution figure
```

Or, equivalently, `make all`.

## Slides

`slides.pdf` is the presentation deck, written in pandoc markdown
(`slides.md`) and rendered with LaTeX beamer.

```bash
make slides        # regenerate figures, then build slides.pdf
```

This needs `pandoc`, a LaTeX distribution with `beamer` (e.g.
`texlive-latex-recommended texlive-latex-extra`), and the Fira Sans font.

`fetch_data.py` downloads the SILVA 138 NR99 full-length sequences and
taxonomy as QIIME 2 `.qza` artifacts from the public QIIME 2 data resources
(no registration required) and extracts them to `data/silva-seqs.fasta` and
`data/silva-tax.tsv`. The downloads are verified against SHA-256 checksums.
Everything else is generated under `results/`.

## Methods compared

| method | description |
|---|---|
| V1–V2 / V3–V4 (soft) | single-region annotation, full posterior |
| V1–V2 / V3–V4 (hard) | single-region annotation, argmax |
| average | naive late fusion of the two soft profiles |
| ensemble | pooled soft distributions (early fusion) |
| **guided** | iterative refinement with the combined profile as prior (proposed) |

## Key result

Median species-level Bray–Curtis distance to truth (depth 1,000):

| V1–V2 | V3–V4 | average | guided |
|---:|---:|---:|---:|
| 0.0300 | 0.0337 | 0.0321 | **0.0299** |

The guided ensemble is the best method at every depth and resolves the
complementary *Listeria* / *Vibrio* pairs that neither single region can.

## Requirements

Python 3.11+, `numpy`, `pandas`, `scipy`, `matplotlib`, `biopython`,
`tabulate` (pinned in `requirements.txt` / `pyproject.toml`).

## License

MIT — see [LICENSE](LICENSE).
