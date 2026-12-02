"""Shared utilities for the guided-partitioning Naive-Bayes ensemble benchmark.

This module holds small, dependency-light helpers used by every stage:
IUPAC-aware primer matching, FASTA parsing, and k-mer extraction.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Iterable, Iterator

# IUPAC nucleotide ambiguity codes -> set of concrete bases.
IUPAC = {
    "A": "A",
    "C": "C",
    "G": "G",
    "T": "T",
    "U": "T",
    "M": "AC",
    "R": "AG",
    "W": "AT",
    "S": "CG",
    "Y": "CT",
    "K": "GT",
    "V": "ACG",
    "H": "ACT",
    "D": "AGT",
    "B": "CGT",
    "N": "ACGT",
}

_COMPLEMENT = str.maketrans("ACGTURYMKSWHBVDNacgturymkswhbvdn",
                            "TGCAAYRKMSWDVBHNtgcaayrkmswdvbhn")


def reverse_complement(seq: str) -> str:
    return seq.translate(_COMPLEMENT)[::-1]


def _iupac_regex(primer: str) -> str:
    """Turn an IUPAC primer into a regex matching any concrete base it allows."""
    return "".join(f"[{IUPAC.get(c.upper(), c.upper())}]" for c in primer)


def find_primer(seq: str, primer: str, max_mismatch: int = 2) -> int | None:
    """Return the 0-based start index of the best match of ``primer`` in ``seq``.

    ``primer`` may contain IUPAC codes. A sliding window is scored by counting
    concrete positions that disagree (IUPAC codes match any base they allow).
    Returns the leftmost position with the fewest mismatches, or None when no
    window has <= ``max_mismatch`` mismatches.
    """
    seq = seq.upper()
    primer = primer.upper()
    allowed = [IUPAC.get(c, c) for c in primer]
    n = len(primer)
    best_pos, best_mm = None, max_mismatch + 1
    for i in range(len(seq) - n + 1):
        mm = 0
        for j, c in enumerate(primer):
            if seq[i + j] not in allowed[j]:
                mm += 1
                if mm > max_mismatch:
                    break
        if mm <= max_mismatch and mm < best_mm:
            best_mm, best_pos = mm, i
    return best_pos


# Standard 16S primers used to delimit the two regions (E. coli coordinates).
PRIMERS = {
    # 27F forward, 338R reverse (V1-V2 amplicon ~ 8-355).
    "V1-V2": ("AGAGTTTGATCMTGGCTCAG", "GCTGCCTCCCGTAGGAGT"),
    # 341F forward, 806R reverse (V3-V4 amplicon ~ 341-806).
    "V3-V4": ("CCTACGGGNGGCWGCAG", "GGACTACHVGGGTWTCTAAT"),
}


def extract_region(seq: str, region: str, max_mismatch: int = 2) -> str | None:
    """Extract a primer-delimited 16S region from a full-length sequence.

    The forward primer is matched on the forward strand; the reverse primer is
    matched as its reverse complement (i.e. on the forward strand). The returned
    fragment runs from the forward-primer start to the reverse-primer end.
    """
    fwd, rev = PRIMERS[region]
    start = find_primer(seq, fwd, max_mismatch)
    if start is None:
        return None
    rev_rc = reverse_complement(rev)
    end = find_primer(seq, rev_rc, max_mismatch)
    if end is None:
        return None
    end += len(rev_rc)
    if end <= start:
        return None
    return seq[start:end]


def read_fasta(path: str) -> Iterator[tuple[str, str]]:
    """Yield (header, sequence) pairs from a FASTA file."""
    header, chunks = None, []
    with open(path) as fh:
        for line in fh:
            line = line.rstrip("\n")
            if line.startswith(">"):
                if header is not None:
                    yield header, "".join(chunks)
                header, chunks = line[1:].split()[0], []
            elif line:
                chunks.append(line.strip())
    if header is not None:
        yield header, "".join(chunks)


def kmers(seq: str, k: int = 8) -> Counter[str]:
    """Return a Counter of all k-mers in ``seq`` (forward strand)."""
    seq = seq.upper()
    return Counter(seq[i:i + k] for i in range(len(seq) - k + 1))


def iter_kmers(seq: str, k: int = 8) -> Iterable[str]:
    seq = seq.upper()
    return (seq[i:i + k] for i in range(len(seq) - k + 1))
