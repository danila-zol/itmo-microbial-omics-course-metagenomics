"""Download and extract the SILVA 138 NR99 reference (no local cache needed).

Fetches the full-length 16S sequences and their taxonomy as QIIME 2 ``.qza``
artifacts from the public QIIME 2 data resources (no registration required)
and extracts them to plain FASTA/TSV. Uses only the Python standard library.

Outputs (under ``data/`` by default):
  silva-seqs.fasta   full-length SILVA 138 NR99 sequences (feature id -> seq)
  silva-tax.tsv      ``Feature ID<TAB>Taxon`` (SILVA 7-rank taxonomy string)

The downloaded ``.qza`` files are kept in ``data/`` and verified against
SHA-256 checksums so the reference is bit-for-bit reproducible.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
import urllib.request
import zipfile
from pathlib import Path

# QIIME 2 data resources host SILVA 138 NR99 full-length sequences/taxonomy
# as .qza artifacts. The .qza is a zip archive; the payload lives under a
# UUID-named directory, so we match the member by its trailing path.
BASE_URL = "https://data.qiime2.org/{version}/common"

ARTIFACTS = {
    "silva-138-99-seqs.qza": {
        "sha256": "62e7804fcb1a551907b332787305a3c5636f6747294d63150db3f40c46899415",
        "member_suffix": "data/dna-sequences.fasta",
        "out": "silva-seqs.fasta",
    },
    "silva-138-99-tax.qza": {
        "sha256": "9acb24ea641df63b2a519de81a5d720bb686a948d3188e80bcc047c032503379",
        "member_suffix": "data/taxonomy.tsv",
        "out": "silva-tax.tsv",
    },
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    print(f"downloading {url}", file=sys.stderr)
    with urllib.request.urlopen(url) as resp, open(tmp, "wb") as fh:
        total = int(resp.headers.get("Content-Length", 0))
        done = 0
        while True:
            chunk = resp.read(1 << 20)
            if not chunk:
                break
            fh.write(chunk)
            done += len(chunk)
            if total:
                pct = 100 * done / total
                print(f"\r  {done / 1e6:7.1f} / {total / 1e6:7.1f} MB "
                      f"({pct:5.1f}%)", end="", file=sys.stderr)
    print(file=sys.stderr)
    tmp.replace(dest)


def extract_member(qza: Path, member_suffix: str, out: Path) -> None:
    with zipfile.ZipFile(qza) as z:
        member = next(n for n in z.namelist() if n.endswith(member_suffix))
        with z.open(member) as src, open(out, "wb") as dst:
            while True:
                chunk = src.read(1 << 20)
                if not chunk:
                    break
                dst.write(chunk)
    print(f"extracted {out}", file=sys.stderr)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--version", default="2024.2",
                    help="QIIME 2 data-resources release tag")
    ap.add_argument("--force", action="store_true",
                    help="re-download even if outputs already exist")
    args = ap.parse_args()

    data_dir = Path(args.data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)

    for name, spec in ARTIFACTS.items():
        out = data_dir / spec["out"]
        if out.exists() and not args.force:
            print(f"{out} already present; skipping (use --force to redo)",
                  file=sys.stderr)
            continue

        qza = data_dir / name
        if not qza.exists() or args.force:
            url = f"{BASE_URL.format(version=args.version)}/{name}"
            download(url, qza)

        got = sha256(qza)
        if got != spec["sha256"]:
            print(f"ERROR: checksum mismatch for {qza}\n"
                  f"  expected {spec['sha256']}\n  got      {got}",
                  file=sys.stderr)
            return 1

        extract_member(qza, spec["member_suffix"], out)

    print(f"done. reference inputs are in {data_dir}/", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
