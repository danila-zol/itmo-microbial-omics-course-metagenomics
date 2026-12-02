"""Build slides/deck.pptx to match the Beamer deck (slides/deck.pdf).

All layout numbers are taken from the compiled Beamer PDF: positions are in
TeX points on the 453.54 x 255.12 pt page and are linearly mapped onto the
13.333 x 7.5 in (16:9) PowerPoint page, with the same 2.1167x font scale, so
the two decks line up almost exactly.

Run from the repository root:

    python3 slides/make_pptx.py
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
FIG = HERE / "figures"
OUT = HERE / "deck.pptx"

# ---------------------------------------------------------------- palette
FONT = "DejaVu Sans"          # matches the Beamer (fontspec) exactly
INK = RGBColor(0x1B, 0x2A, 0x33)
ACCENT = RGBColor(0x1F, 0x6F, 0x8B)
ACCENT_DARK = RGBColor(0x19, 0x59, 0x6F)
WARN = RGBColor(0xB0, 0x3A, 0x2E)
LIGHT = RGBColor(0xE9, 0xF1, 0xF3)
GREY = RGBColor(0x6B, 0x74, 0x7B)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

IN_PER_PT = 13.333 / 453.54      # TeX pt -> inch
FONT_SCALE = IN_PER_PT * 72      # 2.1167

W, H = 13.333, 7.5
GITHUB = "https://github.com/danila-zol/itmo-microbial-omics-course-metagenetics-part3"


def IN(pt: float):
    return Inches(pt * IN_PER_PT)


def FS(pt: float):
    return Pt(pt * FONT_SCALE)


# ---------------------------------------------------------------- helpers
def rect(slide, x, y, w, h, fill, *, rounded=False, shadow=False):
    shp = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
        IN(x), IN(y), IN(w), IN(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    shp.line.fill.background()
    if not shadow:
        shp.shadow.inherit = False
    if rounded:
        try:
            shp.adjustments[0] = 0.08
        except Exception:
            pass
    return shp


def rule(slide, y, x0, x1, thick):
    rect(slide, x0, y - thick / 2, x1 - x0, thick, INK)


def text(slide, x, y, w, h, segments, size, *, color=INK, bold=False,
         italic=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         space_after=0, line=1.0):
    tb = slide.shapes.add_textbox(IN(x), IN(y), IN(w), IN(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line
    p.space_after = FS(space_after)
    if isinstance(segments, str):
        segments = [segments]
    elif isinstance(segments, tuple):
        segments = [segments]
    for seg in segments:
        t, fmt = (seg, {}) if isinstance(seg, str) else seg
        r = p.add_run()
        r.text = t
        r.font.name = FONT
        r.font.size = FS(fmt.get("size", size))
        r.font.bold = fmt.get("bold", bold)
        r.font.italic = fmt.get("italic", italic)
        r.font.color.rgb = fmt.get("color", color)
    return tf


def bullets(slide, x, y, w, h, items, size, *, space_after=8, indent=10.7):
    """items: list of segment-lists; each gets an accent filled bullet."""
    tb = slide.shapes.add_textbox(IN(x), IN(y), IN(w), IN(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    for i, segs in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.0
        p.space_after = FS(space_after)
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(int(IN(indent))))
        pPr.set("indent", str(-int(IN(indent))))
        buClr = pPr.makeelement(qn("a:buClr"), {})
        buClr.append(buClr.makeelement(qn("a:srgbClr"), {"val": "1F6F8B"}))
        pPr.append(buClr)
        pPr.append(pPr.makeelement(qn("a:buSzPct"), {"val": "80000"}))
        pPr.append(pPr.makeelement(qn("a:buFont"), {"typeface": FONT}))
        pPr.append(pPr.makeelement(qn("a:buChar"), {"char": "●"}))
        if isinstance(segs, str):
            segs = [segs]
        for seg in segs:
            t, fmt = (seg, {}) if isinstance(seg, str) else seg
            r = p.add_run()
            r.text = t
            r.font.name = FONT
            r.font.size = FS(fmt.get("size", size))
            r.font.bold = fmt.get("bold", False)
            r.font.italic = fmt.get("italic", False)
            r.font.color.rgb = fmt.get("color", INK)


def badge(slide, cx, cy, num, size):
    d = size / 2
    shp = slide.shapes.add_shape(MSO_SHAPE.OVAL, IN(cx - d), IN(cy - d),
                                 IN(size), IN(size))
    shp.fill.solid()
    shp.fill.fore_color.rgb = ACCENT
    shp.line.fill.background()
    shp.shadow.inherit = False
    tf = shp.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = str(num)
    r.font.name = FONT
    r.font.size = FS(5.6)
    r.font.bold = True
    r.font.color.rgb = WHITE


def picture(slide, name, x0, y0, x1, y1):
    img = FIG / name
    from PIL import Image
    w_px, h_px = Image.open(img).size
    w, h = x1 - x0, y1 - y0
    # keep aspect ratio, centre inside the box
    if w * h_px / w_px > h:
        w = h * w_px / h_px
    else:
        h = w * h_px / w_px
    left = x0 + ((x1 - x0) - w) / 2
    top = y0 + ((y1 - y0) - h) / 2
    slide.shapes.add_picture(str(img), IN(left), IN(top), IN(w), IN(h))


def frame_title(slide, txt):
    bar = rect(slide, 0, 0, 453.54, 22.1, LIGHT)
    tf = bar.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = IN(8.5)
    tf.margin_right = IN(8.5)
    tf.margin_top = 0
    tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    r = p.add_run()
    r.text = txt
    r.font.name = FONT
    r.font.size = FS(12)
    r.font.bold = True
    r.font.color.rgb = ACCENT_DARK


def page_no(slide, n):
    text(slide, 430, 247.5, 16.4, 7, str(n), 6, color=GREY, align=PP_ALIGN.RIGHT)


def ensure_png(name):
    pdf, png = FIG / f"{name}.pdf", FIG / f"{name}.png"
    if png.exists() and png.stat().st_mtime >= pdf.stat().st_mtime:
        return
    subprocess.run(["pdftoppm", "-png", "-r", "300", "-singlefile",
                    str(pdf), str(FIG / name)], check=True)


# ---------------------------------------------------------------- slides
def slide_title(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    # title block (light, subtle shadow) as in the Beamer titlepage
    block = rect(s, 10.9, 30.0, 450.6 - 10.9, 98.6 - 30.0, LIGHT,
                 rounded=True, shadow=True)
    block.shadow.inherit = True

    text(s, 20, 34, 413.5, 24,
         ("Guided partitioning for metabarcoding", {"bold": True}),
         17.2, color=ACCENT_DARK, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 20, 57, 413.5, 14,
         ("An ensemble of region-specific Naive Bayes classifiers for V1–V2", {"bold": True}),
         10.9, color=ACCENT_DARK, align=PP_ALIGN.CENTER)
    text(s, 20, 71, 413.5, 14, ("and V3–V4", {"bold": True}),
         10.9, color=ACCENT_DARK, align=PP_ALIGN.CENTER)

    text(s, 0, 198, 453.54, 12, "Course project · Microbial Omics", 8,
         color=GREY, align=PP_ALIGN.CENTER)
    text(s, 0, 217, 453.54, 12, GITHUB, 8, color=ACCENT, align=PP_ALIGN.CENTER)


def slide_problem(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    frame_title(s, "1 · The problem: two regions, two conflicting profiles")

    bullets(s, 21.5, 33, 213, 100, [
        [("Metabarcoding", {"bold": True}),
         " sequences a marker gene (16S rRNA) to profile a microbial community."],
        ["Studies now sequence ", ("several regions in parallel", {"bold": True}),
         " — V1–V2 (27F/338R) and V3–V4 (341F/806R)."],
        [("Annotating regions separately", {"bold": True, "color": WARN}),
         " leaves conflicting profiles, with no principled way to reconcile them."],
    ], 9, space_after=6)

    picture(s, "problem.png", 243.7, 38.1, 442.6, 76.7)

    text(s, 10.9, 132, 220, 12,
         [("Why they disagree", {"bold": True}), ": different resolution."],
         9, color=INK)

    # booktabs table
    hdr = ["pair", "V1–V2", "V3–V4"]
    rows = [["Listeria", ("distinct", {}), ("identical", {"bold": True, "color": WARN})],
            ["Vibrio", ("identical", {"bold": True, "color": WARN}), ("distinct", {})]]
    text(s, 16.9, 148.5, 60, 12, hdr[0], 9)
    text(s, 55, 148.5, 57, 12, hdr[1], 9, align=PP_ALIGN.CENTER)
    text(s, 110, 148.5, 58, 12, hdr[2], 9, align=PP_ALIGN.CENTER)
    for i, (name, a, b) in enumerate(rows):
        y = 166.0 if i == 0 else 177.0
        text(s, 16.9, y, 55, 12, (name, {"italic": True}), 9)
        text(s, 55, y, 57, 12, a[0], 9, align=PP_ALIGN.CENTER,
             bold=a[1].get("bold", False), color=a[1].get("color", INK))
        text(s, 110, y, 58, 12, b[0], 9, align=PP_ALIGN.CENTER,
             bold=b[1].get("bold", False), color=b[1].get("color", INK))
    rule(s, 147.42, 10.9, 167.1, 0.87)
    rule(s, 165.35, 10.9, 167.1, 0.55)
    rule(s, 194.24, 10.9, 167.1, 0.87)

    text(s, 227.7, 132, 200, 12, ("General idea", {"bold": True}), 9)

    items = [
        [("one classifier per region, keep the ", {}),
         ("full posterior", {"bold": True}), ";"],
        [("combine", {"bold": True}), " the two predictive distributions;"],
        [("guide", {"bold": True}),
         " each region with the combined profile, so an ambiguous pair "
         "inherits the other region's split."],
    ]
    ypos = [146.0, 172.0, 187.0]
    hpos = [24, 12, 44]
    for i, (segs, y, hh) in enumerate(zip(items, ypos, hpos), start=1):
        badge(s, 229.6, y + 4.2, i, 9.5)
        text(s, 240.0, y, 200, hh, segs, 9)

    text(s, 218.1, 225, 150, 12, "Same spirit as SMURF / q2-sidle.", 8, color=GREY)

    page_no(s, 2)


def slide_methods(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    frame_title(s, "2 · Methods: per-region Naive Bayes + guided refinement")

    text(s, 0, 35, 453.54, 12, ("Pipeline", {"bold": True}), 9, align=PP_ALIGN.CENTER)
    picture(s, "pipeline-lr.png", 18.1, 50.6, 435.5, 79.3)

    text(s, 0, 92, 453.54, 12, ("Guided refinement (proposed)", {"bold": True}),
         9, align=PP_ALIGN.CENTER)
    picture(s, "guided-lr.png", 50.4, 107.8, 403.2, 160.8)

    text(s, 10.9, 175, 218, 55,
         [("Setup.", {"bold": True}),
          " 38 species from SILVA 138 NR99 · NB on 8-mers, α = 1 · "
          "10 communities × 3 depths × 10 seeds = 1.24 M reads, 0.5 % error · "
          "fair budget: N reads per region vs. N/2 + N/2 for the combined arms."],
         8)
    text(s, 240, 175, 200, 55,
         [("Intuition.", {"bold": True}),
          " A region that cannot separate a pair has a flat likelihood, so the "
          "combined prior dominates and it inherits the other region's split; "
          "for informative pairs the likelihood dominates."],
         8)

    text(s, 0, 224, 453.54, 12,
         [("Code: ", {"bold": True}), (GITHUB, {"color": ACCENT})],
         8, align=PP_ALIGN.CENTER)

    page_no(s, 3)


def slide_results_1(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    frame_title(s, "3 · Results: the guided ensemble is the most accurate profile")

    text(s, 10.9, 38, 210, 24,
         ["Median species-level ", ("Bray–Curtis distance to truth", {"bold": True}),
          " (lower is better):"], 9)

    # booktabs table, right aligned
    cols = [40.5, 78.8, 117.2, 155.5, 197.3]
    hdr = ["depth", "V1–V2", "V3–V4", "avg.", "guided"]
    data = [["200", "0.0659", "0.0679", "0.0659", "0.0657"],
            ["1 000", "0.0300", "0.0337", "0.0321", "0.0299"],
            ["5 000", "0.0133", "0.0134", "0.0134", "0.0133"]]
    for c, h in enumerate(hdr):
        text(s, cols[c] - 40, 67.0, 40, 12, h, 9, align=PP_ALIGN.RIGHT,
             bold=(c == 4))
    for r, row in enumerate(data):
        y = 85.0 + r * 11.0
        for c, v in enumerate(row):
            text(s, cols[c] - 40, y, 40, 12, v, 9, align=PP_ALIGN.RIGHT,
                 bold=(c == 4))
    rule(s, 64.99, 10.9, 200.8, 0.87)
    rule(s, 82.92, 10.9, 200.8, 0.55)
    rule(s, 122.77, 10.9, 200.8, 0.87)

    text(s, 10.9, 127, 195, 62,
         ["At depth 1 000: ", ("−11 %", {"bold": True, "color": ACCENT}),
          " vs V3–V4 and ", ("−7 %", {"bold": True, "color": ACCENT}),
          " vs naive averaging. Averaging the separate annotations is ",
          ("worse", {"italic": True}),
          " than the stronger region alone — the guided step removes the weaker "
          "region's false positives."], 9)

    picture(s, "complementary-slide.png", 218.1, 41.0, 442.6, 119.6)

    text(s, 224, 126, 214, 100,
         [("Figure 1. ", {"bold": True}),
          "Complementary resolution (depth 1 000, seed 0). ",
          ("Left:", {"italic": True}),
          " the Vibrio pair is identical in V1–V2, so V1–V2 reports a flat "
          "50/50 split (0.125/0.125; truth 0.150/0.100), while V3–V4 and guided "
          "recover 60/40. ",
          ("Right:", {"italic": True}),
          " the Listeria pair is identical in V3–V4, so V3–V4 reports "
          "0.098/0.098 (truth 0.120/0.080), while V1–V2 and guided recover it. "
          "Neither region resolves both pairs; the guided ensemble does."],
         8)

    page_no(s, 4)


def slide_results_2(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    frame_title(s, "3 · Results: the guided ensemble is the most accurate profile")

    picture(s, "paired-slide.png", 10.9, 35.1, 248.4, 178.8)

    text(s, 15, 185, 232, 50,
         [("Figure 2. ", {"bold": True}),
          "Paired difference (guided minus baseline) in species-level "
          "Bray–Curtis (negative = guided closer to truth), one point per "
          "community × depth × seed. Box = IQR, line = median."], 8)

    text(s, 257.0, 32, 200, 12, ("Takeaways", {"bold": True}), 9)

    bullets(s, 268.5, 46.5, 185, 150, [
        ["Best at ", ("every depth", {"bold": True}),
         "; at least as good as the best single-region / naive-average profile in ",
         ("64 %", {"bold": True, "color": ACCENT}),
         " of benchmarks (strictly better in 31 %)."],
        ["Resolves taxa that ", ("neither region can resolve alone", {"bold": True}),
         " (Listeria, Vibrio)."],
        ["Far better than ", ("hard", {"bold": True}),
         " assignment: on the complementary community, V1–V2 soft scores 0.045 "
         "vs 0.170 hard; V3–V4 0.045 vs 0.104."],
        ["Beats ", ("naive combination", {"bold": True}), " of the two annotations."],
    ], 9, space_after=6)

    text(s, 257.0, 208, 195, 40,
         [("Limitation.", {"bold": True}),
          " One reference sequence per species, substitution-only error model, "
          "closed reference containing every simulated taxon."], 8, color=GREY)

    page_no(s, 5)


def main():
    for name in ("problem", "pipeline-lr", "guided-lr"):
        ensure_png(name)

    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)

    slide_title(prs)
    slide_problem(prs)
    slide_methods(prs)
    slide_results_1(prs)
    slide_results_2(prs)

    prs.save(OUT)
    print(f"wrote {OUT} ({len(prs.slides._sldIdLst)} slides)")


if __name__ == "__main__":
    main()
