#!/usr/bin/env bash
# Rebuild the Beamer deck from scratch.
#
#   ./build.sh
#
# Requirements:
#   - XeLaTeX + pdfcrop (TeX Live)
#   - node/npx and a Chrome/Chromium binary (for the Mermaid diagrams)
#   - pdftoppm (poppler) to rasterise the diagrams for the PPTX
#   - python-pptx (for make_pptx.py)
#   - the Python environment from ../requirements.txt (for make_figures.py),
#     with results/benchmark/* already produced by the main pipeline.
#
# Set PUPPETEER_EXECUTABLE_PATH if Chrome is not at /usr/bin/google-chrome.
set -euo pipefail
cd "$(dirname "$0")"

export PUPPETEER_EXECUTABLE_PATH="${PUPPETEER_EXECUTABLE_PATH:-/usr/bin/google-chrome}"
MMDC="npx -y @mermaid-js/mermaid-cli@11"

echo "==> rendering Mermaid diagrams"
$MMDC -i figures/problem.mmd -o figures/problem.pdf -b white
pdfcrop --margins 4 figures/problem.pdf figures/problem.pdf

printf '{ "themeVariables": { "fontSize": "18px" } }' > figures/cfg.json
for n in pipeline-lr guided-lr; do
  $MMDC -i "figures/$n.mmd" -o "figures/$n.pdf" -b white -c figures/cfg.json
  pdfcrop --margins 4 "figures/$n.pdf" "figures/$n.pdf"
done
rm -f figures/cfg.json

echo "==> rendering result figures (larger fonts)"
(cd .. && python3 slides/make_figures.py)

echo "==> compiling deck"
xelatex -interaction=nonstopmode deck.tex >/dev/null
xelatex -interaction=nonstopmode deck.tex >/dev/null

rm -f deck.aux deck.log deck.nav deck.out deck.snm deck.toc deck.vrb

echo "==> building pptx"
(cd .. && python3 slides/make_pptx.py >/dev/null)

echo "==> done: slides/deck.pdf, slides/deck.pptx"
