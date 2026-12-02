#!/usr/bin/env bash
# Build slides.pdf from slides.md (pandoc markdown -> LaTeX beamer).
#
# Regenerates the figures used on the slides first, so the deck always matches
# the current results. Requires pandoc + a LaTeX distribution with beamer
# (xelatex) and the Fira Sans font.
set -euo pipefail
cd "$(dirname "$0")/.."

python3 scripts/plot_complementary.py
python3 scripts/make_slides.py

pandoc slides.md \
    -t beamer \
    -o slides.pdf \
    --pdf-engine=xelatex \
    --metadata linkcolor=blue

echo "wrote slides.pdf"
