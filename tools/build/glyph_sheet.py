"""Images of every glyph of a draft that differs from its base, each drawn from the base beside the
draft's glyph at the same size per em, with a line at each origin and advance, to look at before a
draft is called done.

A glyph that BASE (Arimo or Tinos, the same style) has by name differs when its outline (components
decomposed) or its advance does; its row gives its name, the move of its left edge and the base's
and the draft's advances. A glyph that OUTLINES (FACE.outlines.tsv of `arabic_observed.py`) lists
is drawn from NOTO's glyphs at their places, in the draft's units, and its row gives its name, its
move across, its count of joining strokes and the draft's advance over Noto's.

Writes OUT-01.png with the COUNT (50) rows that moved most, larger, and OUT-02.png and on with every
row, PER_PAGE (240) to a page, in the order of the draft's glyphs; prints the counts. With HAMZA
(FACE.hamza.tsv of `hamza_move.py`), writes OUT-hamza.png alone, with a row for each glyph whose
hamza the build moved up, its amount in the label, largest first; with MARKS (FACE.marks.tsv of
`vowel_marks.py`), OUT-marks.png with the vowel marks that the build moved up or down.

`uv run -q --with fonttools --with freetype-py --with pillow python3 -I -B glyph_sheet.py OUT DRAFT BASE [--noto NOTO --outlines OUTLINES [--hamza HAMZA | --marks MARKS]] [--count N] [--per-page N]`
"""
import argparse
import os
import sys

import freetype
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outline_check  # noqa: E402

LABEL = 200
COLUMNS = 6


class Face:
    def __init__(self, path, em):
        self.ft = freetype.Face(path)
        self.ft.set_char_size(em * 64)
        self.em = em
        self.upem = self.ft.units_per_EM

    def pixels(self, units):
        return round(units * self.em / self.upem)

    def draw(self, image, glyphs, x, y, advance):
        """Draws `glyphs` [(glyph, x, y) in units] with the origin at pixel (x, y), the baseline,
        and a line at the origin and at `advance`."""
        pen = ImageDraw.Draw(image)
        for at in (x, x + self.pixels(advance)):
            pen.line((at, y - self.em, at, y + self.em // 3), fill=190)
        for glyph, dx, dy in glyphs:
            self.ft.load_glyph(glyph, freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_RENDER)
            slot = self.ft.glyph
            bitmap = slot.bitmap
            if not bitmap.width:
                continue
            ink = Image.frombytes("L", (bitmap.width, bitmap.rows), bytes(bitmap.buffer))
            left = x + self.pixels(dx) + slot.bitmap_left
            top = y - self.pixels(dy) - slot.bitmap_top
            image.paste(0, (left, top), ink)


def rows_of(draft, base, noto, listed):
    """[(label, how far it moved, ("base" or "noto", [(glyph, x, y)], advance), draft glyph id, draft advance)]."""
    rows = []
    base_order = {name: index for index, name in enumerate(base.getGlyphOrder())}
    draft_hmtx, base_hmtx = draft["hmtx"].metrics, base["hmtx"].metrics
    for index, name in enumerate(draft.getGlyphOrder()):
        advance = draft_hmtx[name][0]
        if name in listed:
            parts, _, move, strokes = listed[name]
            glyphs = [tuple(int(v) for v in part.split(":")) for part in parts.split(";")]
            noto_advance = max(x + noto["hmtx"].metrics[noto.getGlyphOrder()[g]][0] for g, x, _ in glyphs)
            stroke_count = 0 if strokes == "-" else len(strokes.split(";"))
            ratio = advance / (noto_advance * draft["head"].unitsPerEm / noto["head"].unitsPerEm) if noto_advance else 1
            label = f"{name} move {move} strokes {stroke_count} adv x{ratio:.2f}"
            rows.append((label, abs(int(move)), ("noto", glyphs, noto_advance), index, advance))
            continue
        if name not in base_order:
            continue
        ours, theirs = outline_check.drawn(draft, name), outline_check.contours(base, name)
        if ours == theirs and advance == base_hmtx[name][0]:
            continue
        move = (min(p[0] for c in ours for p in c) - min(p[0] for c in theirs for p in c)) if ours and theirs else 0
        label = f"{name} move {move} adv {base_hmtx[name][0]}>{advance}"
        rows.append((label, abs(move), ("base", [(base_order[name], 0, 0)], base_hmtx[name][0]), index, advance))
    return rows


def page(path, rows, faces, em):
    row_height, cell = 2 * em, 2 * em
    per_column = (len(rows) + COLUMNS - 1) // COLUMNS
    width = LABEL + 2 * cell
    image = Image.new("L", (COLUMNS * width, max(per_column, 1) * row_height), 255)
    pen = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=12)
    for index, (label, _, (kind, glyphs, base_advance), glyph, advance) in enumerate(rows):
        x0, y0 = (index // per_column) * width, (index % per_column) * row_height
        baseline = y0 + round(row_height * 0.7)
        pen.line((x0, y0, x0 + width, y0), fill=200)
        pen.multiline_text((x0 + 4, y0 + 4), label.replace(" move", "\nmove", 1).replace(" hamza", "\nhamza", 1).replace(" marks", "\nmarks", 1), fill=0, font=font)
        faces[kind].draw(image, glyphs, x0 + LABEL + em // 4, baseline, base_advance)
        faces["draft"].draw(image, [(glyph, 0, 0)], x0 + LABEL + cell + em // 4, baseline, advance)
    image.save(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out")
    parser.add_argument("draft")
    parser.add_argument("base")
    parser.add_argument("--noto")
    parser.add_argument("--outlines")
    parser.add_argument("--hamza")
    parser.add_argument("--marks")
    parser.add_argument("--count", type=int, default=50)
    parser.add_argument("--per-page", type=int, default=240)
    arguments = parser.parse_args()
    draft, base = TTFont(arguments.draft), TTFont(arguments.base)
    noto = TTFont(arguments.noto) if arguments.noto else None
    listed = {}
    if arguments.outlines:
        for line in open(arguments.outlines):
            name, *entry = line.rstrip("\n").split("\t")
            listed[name] = entry
    rows = rows_of(draft, base, noto, listed)

    def faces(em):
        found = {"draft": Face(arguments.draft, em), "base": Face(arguments.base, em)}
        if arguments.noto:
            found["noto"] = Face(arguments.noto, em)
        return found

    if arguments.hamza or arguments.marks:
        kind, path, column = ("hamza", arguments.hamza, 2) if arguments.hamza else ("marks", arguments.marks, 1)
        amounts = {fields[0]: int(fields[column]) for fields in (line.rstrip("\n").split("\t") for line in open(path))}
        names = draft.getGlyphOrder()
        moved = [(f"{row[0].split(' ')[0]} {kind} {amounts[names[row[3]]]:+d}", abs(amounts[names[row[3]]]), *row[2:]) for row in rows if names[row[3]] in amounts]
        page(f"{arguments.out}-{kind}.png", sorted(moved, key=lambda row: -row[1]), faces(72), 72)
        print(f"{arguments.out}: {len(moved)} glyphs of the {kind} list")
        return
    page(f"{arguments.out}-01.png", sorted(rows, key=lambda row: -row[1])[:arguments.count], faces(72), 72)
    small = faces(40)
    pages = [rows[at:at + arguments.per_page] for at in range(0, len(rows), arguments.per_page)]
    for number, part in enumerate(pages, 2):
        page(f"{arguments.out}-{number:02}.png", part, small, 40)
    print(f"{arguments.out}: {len(rows)} glyphs differ from their base, {len(listed)} drawn from Noto, {len(pages) + 1} pages")


if __name__ == "__main__":
    main()
