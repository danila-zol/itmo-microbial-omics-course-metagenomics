# Slide deck (LaTeX Beamer)

The 5-minute presentation as a Beamer PDF. Source of the narrative is
[`../slides.md`](../slides.md); the figures come from the main pipeline under
`../results/benchmark/`.

| file | purpose |
|---|---|
| `deck.tex` | Beamer source (XeLaTeX, DejaVu Sans for Unicode) |
| `deck.pdf` | compiled Beamer deck |
| `deck.pptx` | native PowerPoint version (16:9, editable text), laid out to mirror the Beamer geometry |
| `make_pptx.py` | builds `deck.pptx` with `python-pptx` from the Beamer's measured layout |
| `figures/*.mmd` | Mermaid sources for the three diagrams |
| `figures/*.pdf` | cropped vector diagrams included in the Beamer deck |
| `figures/*.png` | 300-dpi raster of the diagrams, used by the PPTX |
| `figures/*-slide.png` | result figures re-rendered with larger fonts |
| `make_figures.py` | regenerates the two `*-slide.png` figures |
| `build.sh` | full rebuild (diagrams → figures → PDF + PPTX) |

## Layout

The deck has a title page plus **three content slides** (matching `slides.md`):

1. **Problem** — why separate per-region annotation is not enough.
2. **Methods** — per-region Naive Bayes + guided refinement (two diagrams).
3. **Results** — accuracy table, complementary resolution, paired comparison
   (two overlays: figures then takeaways).

## Build

```bash
./build.sh
```

This needs XeLaTeX + `pdfcrop`, `npx` with a Chrome/Chromium binary, and the
Python environment from [`../requirements.txt`](../requirements.txt). The
benchmark outputs under `../results/benchmark/` must exist first
(`make all` at the repository root).

To compile only the PDF (figures already present):

```bash
xelatex deck.tex && xelatex deck.tex
```

To rebuild only the PPTX (needs `python-pptx` from the `dev` extras):

```bash
pip install -e '.[dev]'   # from the repo root, once
python3 make_pptx.py
```
