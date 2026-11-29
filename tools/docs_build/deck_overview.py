"""Save one picture of every slide of the presentation PDF, two per row (for review).

    python tools/docs_build/deck_overview.py <presentation.pdf> <overview.png> [dpi]

Needs PyMuPDF (requirements.txt in this folder).
"""
import sys

import pymupdf


def main(pdf, out, dpi=60):
    doc = pymupdf.open(pdf)
    slides = [page.get_pixmap(dpi=dpi) for page in doc]
    w, h = slides[0].width, slides[0].height
    cols, gap = 2, 16
    rows = (len(slides) + cols - 1) // cols
    sheet = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, cols * (w + gap) + gap, rows * (h + gap) + gap), False)
    sheet.clear_with(200)
    for i, pix in enumerate(slides):
        pix.set_origin(gap + (i % cols) * (w + gap), gap + (i // cols) * (h + gap))
        sheet.copy(pix, pix.irect)
    sheet.save(out)
    print(f"overview: {len(slides)} slides, {sheet.width} x {sheet.height} px -> {out}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 60))
