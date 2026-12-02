"""Build a small, curated 16S reference with two primer-delimited regions.

Reads the SILVA 138 NR99 sequence/taxonomy files (downloaded and extracted by
``scripts/fetch_data.py``), selects one representative full-length sequence
per species, and extracts the V1-V2 and V3-V4 fragments by primer matching.

Outputs (under results/reference/):
  reference.fasta        one record per (species, region), id = <species>|<region>
  reference.tsv          species, genus, region, length, source feature id
  regions.fasta          per-region FASTA (V1-V2.fasta, V3-V4.fasta)
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

from common import extract_region, read_fasta

# Curated species list: a spread of phyla plus deliberately close relatives so
# that some pairs are hard to tell apart in one region but not the other.
SPECIES = [
    # Proteobacteria
    "Escherichia_coli", "Salmonella_enterica",
    "Pseudomonas_aeruginosa", "Pseudomonas_putida",
    # Bacteroidota
    "Bacteroides_fragilis", "Bacteroides_thetaiotaomicron", "Bacteroides_vulgatus",
    "Parabacteroides_distasonis", "Parabacteroides_goldsteinii",
    "Prevotella_copri", "Alistipes_finegoldii",
    # Verrucomicrobiota / Firmicutes (Clostridia)
    "Akkermansia_muciniphila",
    "Faecalibacterium_prausnitzii", "Blautia_obeum", "Roseburia_intestinalis",
    "Clostridium_perfringens", "Clostridium_butyricum",
    "Flavonifractor_plautii", "Acetatifactor_muris",
    # Bacilli
    "Bacillus_subtilis", "Bacillus_cereus",
    "Staphylococcus_aureus", "Staphylococcus_epidermidis", "Staphylococcus_warneri",
    "Enterococcus_faecalis", "Enterococcus_faecium", "Enterococcus_hirae",
    "Lactobacillus_fermentum", "Lactobacillus_casei", "Lactobacillus_plantarum",
    "Listeria_monocytogenes", "Listeria_innocua",
    "Streptococcus_pneumoniae", "Streptococcus_salivarius",
    # Actinomycetota
    "Bifidobacterium_longum", "Bifidobacterium_adolescentis",
    "Actinomyces_bowdenii", "Cellulosimicrobium_cellulans",
    # Vibrio pair: identical in V1-V2, separable in V3-V4 (complementary to
    # the Listeria pair, which is identical in V3-V4 but separable in V1-V2).
    "Vibrio_parahaemolyticus", "Vibrio_antiquarius",
]

REGIONS = ["V1-V2", "V3-V4"]

# Feature ids chosen so that the Vibrio pair is *identical* in V1-V2 but
# distinct in V3-V4 (the reverse of the Listeria pair). This makes the two
# regions genuinely complementary in the benchmark.
PREFERRED_FEATURE = {
    "Vibrio_parahaemolyticus": "CP022552.322983.324602",
    "Vibrio_antiquarius": "CP001805.810477.812022",
}


def parse_taxonomy(path: str) -> dict[str, str]:
    """Map feature id -> full SILVA taxonomy string."""
    out = {}
    with open(path) as fh:
        for line in fh:
            if line.startswith("Feature ID"):
                continue
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 2:
                out[parts[0]] = parts[1]
    return out


def species_of(tax: str) -> str | None:
    m = re.search(r"s__([^;]+)", tax)
    return m.group(1) if m else None


def genus_of(tax: str) -> str | None:
    m = re.search(r"g__([^;]+)", tax)
    return m.group(1) if m else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seqs", default="data/silva-seqs.fasta")
    ap.add_argument("--tax", default="data/silva-tax.tsv")
    ap.add_argument("--outdir", default="results/reference")
    ap.add_argument("--max-mismatch", type=int, default=3)
    args = ap.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    tax = parse_taxonomy(args.tax)
    # Group feature ids by species, longest first.
    by_species: dict[str, list[tuple[int, str, str]]] = defaultdict(list)
    for fid, seq in read_fasta(args.seqs):
        t = tax.get(fid)
        if t is None:
            continue
        sp = species_of(t)
        if sp is None or sp not in SPECIES:
            continue
        by_species[sp].append((len(seq), seq, fid))

    missing = [s for s in SPECIES if s not in by_species]
    if missing:
        print(f"WARNING: {len(missing)} species absent from reference: {missing}",
              file=sys.stderr)

    rows = []
    records = []
    for sp in SPECIES:
        if sp not in by_species:
            continue
        # Prefer the longest sequence that yields BOTH regions; partial or
        # mis-annotated records are skipped in favour of a complete one. A
        # preferred feature (if complete) is used first.
        chosen = None
        candidates = sorted(by_species[sp], reverse=True)
        pref = PREFERRED_FEATURE.get(sp)
        if pref is not None:
            for length, seq, fid in candidates:
                if fid == pref:
                    frags = {r: extract_region(seq, r, args.max_mismatch)
                             for r in REGIONS}
                    if all(f is not None for f in frags.values()):
                        chosen = (length, seq, fid, frags)
                    break
        if chosen is None:
            for length, seq, fid in candidates:
                frags = {r: extract_region(seq, r, args.max_mismatch)
                         for r in REGIONS}
                if all(f is not None for f in frags.values()):
                    chosen = (length, seq, fid, frags)
                    break
        if chosen is None:
            print(f"WARNING: no complete sequence for {sp}; skipped",
                  file=sys.stderr)
            continue
        length, seq, fid, frags = chosen
        g = genus_of(tax[fid]) or "NA"
        for region in REGIONS:
            frag = frags[region]
            records.append((f"{sp}|{region}", frag))
            rows.append((sp, g, region, len(frag), fid))

    # Write combined reference and per-region files.
    with open(outdir / "reference.fasta", "w") as fh:
        for hid, frag in records:
            fh.write(f">{hid}\n{frag}\n")

    for region in REGIONS:
        with open(outdir / f"{region}.fasta", "w") as fh:
            for hid, frag in records:
                if hid.endswith(f"|{region}"):
                    fh.write(f">{hid}\n{frag}\n")

    with open(outdir / "reference.tsv", "w") as fh:
        fh.write("species\tgenus\tregion\tlength\tsource_feature\n")
        for sp, g, region, length, fid in rows:
            fh.write(f"{sp}\t{g}\t{region}\t{length}\t{fid}\n")

    n_species = len({r[0] for r in rows})
    print(f"kept {n_species} species, {len(rows)} region records")
    print(f"wrote {outdir / 'reference.fasta'}, {outdir / 'reference.tsv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
