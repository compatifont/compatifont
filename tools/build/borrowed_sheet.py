"""borrowed_sheet.py OUT FACE OFFICE BORROWED: images of the glyphs that a draft's face borrows,
to look at before a draft with borrowed glyphs is called done.

Each row draws, at the same size per em, the face's own glyph of the letter that the character
decomposes to (or of H for a capital and n for the rest, when the face has no such letter of its
base; the borrowed glyph itself in a face that draws neither, such as one whose glyphs are all
borrowed) and the borrowed glyph, each with the box of the Office glyph's ink of its character and a
line at the origin and at the advance; the label gives the glyph's name and character, its font
and factor, and how far its ink box lies from the Office box at the left, right, bottom and top,
in units. FACE is a draft's face, OFFICE the Office face of its style (a file, or FILE#N for a
face of a collection) and BORROWED its FACE.borrowed.tsv of `borrowed_glyphs.py`. The Office face
gives the boxes only.

Writes OUT-01.png and on, PER_PAGE (120) rows to a page in the order of the characters, and
prints the counts.

`uv run -q --with fonttools --with freetype-py --with pillow python3 -I -B borrowed_sheet.py OUT
FACE OFFICE BORROWED [--per-page N]`
"""

import argparse
import os
import sys
import unicodedata
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import freetype
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from borrowed_glyphs import units_per_em
from face_file import open_face

FREETYPE: Any = freetype
EM = 72
LABEL = 260
COLUMNS = 4
# The ink box of a glyph in font units: left, right, bottom, top.
Box = tuple[int, int, int, int]


@dataclass
class Row:
    name: str
    code: int
    font: str
    factor: str
    reference: str


def box(font: TTFont, name: str) -> Box | None:
    """The ink box of the glyph `name`, None for a glyph without ink."""
    glyph: Any = font["glyf"][name]
    glyph.recalcBounds(font["glyf"])
    if glyph.numberOfContours == 0:
        return None
    return glyph.xMin, glyph.xMax, glyph.yMin, glyph.yMax


def reference(code: int, own: Callable[[int], bool]) -> int:
    """The letter that `code` decomposes to and that `own` says the face draws itself, else H
    for a capital and n for the rest."""
    while True:
        parts = unicodedata.decomposition(chr(code)).split()
        if not parts or parts[0].startswith("<"):
            break
        code = int(parts[0], 16)
        if own(code):
            return code
    return ord("H") if unicodedata.category(chr(code)) == "Lu" else ord("n")


def rows_of(face: TTFont, borrowed: Sequence[Sequence[str]]) -> list[Row]:
    """The rows of the listed glyphs, in the order of their characters."""
    cmap = face.getBestCmap() or {}
    names = {fields[0] for fields in borrowed}

    def own(code: int) -> bool:
        name = cmap.get(code)
        return name is not None and name not in names and box(face, name) is not None

    return sorted(
        (
            Row(name, int(code, 16), font, factor, cmap.get(reference(int(code, 16), own), name))
            for name, code, font, _, factor, _ in borrowed
        ),
        key=lambda row: row.code,
    )


def offsets(ours: Box | None, theirs: Box | None) -> str:
    if ours is None or theirs is None:
        return "no ink"
    return " ".join(f"{a - b:+d}" for a, b in zip(ours, theirs, strict=True))


class Drawing:
    """The face drawn by FreeType at EM pixels per em, with the Office boxes."""

    def __init__(self, path: str, face: TTFont, office: TTFont) -> None:
        self.ft: Any = FREETYPE.Face(path)
        self.ft.set_char_size(EM * 64)
        self.face, self.office = face, office
        self.scale = EM / units_per_em(face)
        self.office_scale = EM / units_per_em(office)
        self.office_cmap = office.getBestCmap() or {}

    def glyph(self, image: Image.Image, name: str, code: int, x: int, y: int) -> None:
        """The glyph `name` with its origin at pixel (x, y) on the baseline, the Office box of
        `code` and lines at the origin and the advance."""
        pen = ImageDraw.Draw(image)
        advance = self.face["hmtx"][name][0]
        for at in (x, x + round(advance * self.scale)):
            pen.line((at, y - EM, at, y + EM // 3), fill=190)
        theirs = self.office_cmap.get(code)
        found = box(self.office, theirs) if theirs else None
        if found:
            left, right, bottom, top = (round(v * self.office_scale) for v in found)
            pen.rectangle((x + left, y - top, x + right, y - bottom), outline=120)
        self.ft.load_glyph(
            self.face.getGlyphID(name), FREETYPE.FT_LOAD_NO_HINTING | FREETYPE.FT_LOAD_RENDER
        )
        slot = self.ft.glyph
        bitmap = slot.bitmap
        if bitmap.width:
            ink = Image.frombytes("L", (bitmap.width, bitmap.rows), bytes(bitmap.buffer))
            image.paste(0, (x + slot.bitmap_left, y - slot.bitmap_top), ink)

    def page(self, path: str, rows: Sequence[Row]) -> None:
        row_height, cell = 2 * EM, 2 * EM
        per_column = (len(rows) + COLUMNS - 1) // COLUMNS
        width = LABEL + 2 * cell
        image = Image.new("L", (COLUMNS * width, max(per_column, 1) * row_height), 255)
        pen = ImageDraw.Draw(image)
        font = ImageFont.load_default(size=12)
        cmap = self.face.getBestCmap() or {}
        by_name = {name: code for code, name in cmap.items()}
        for index, row in enumerate(rows):
            x0, y0 = (index // per_column) * width, (index % per_column) * row_height
            baseline = y0 + round(row_height * 0.7)
            pen.line((x0, y0, x0 + width, y0), fill=200)
            theirs = self.office_cmap.get(row.code)
            moved = offsets(box(self.face, row.name), box(self.office, theirs) if theirs else None)
            label = f"{row.name} U+{row.code:04X}\n{row.font} x{row.factor}\nink {moved}"
            pen.multiline_text((x0 + 4, y0 + 4), label, fill=0, font=font)
            self.glyph(
                image, row.reference, by_name.get(row.reference, 0), x0 + LABEL + EM // 4, baseline
            )
            self.glyph(image, row.name, row.code, x0 + LABEL + cell + EM // 4, baseline)
        image.save(path)


def main(argv: Sequence[str] | None = None, write: Callable[[str], None] = print) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out")
    parser.add_argument("face")
    parser.add_argument("office")
    parser.add_argument("borrowed")
    parser.add_argument("--per-page", type=int, default=120)
    arguments = parser.parse_args(argv)
    face, office = TTFont(arguments.face), open_face(arguments.office)
    with open(arguments.borrowed) as file:
        listed = [line.rstrip("\n").split("\t") for line in file if line.strip()]
    rows = rows_of(face, listed)
    drawing = Drawing(arguments.face, face, office)
    pages = [rows[at : at + arguments.per_page] for at in range(0, len(rows), arguments.per_page)]
    for number, part in enumerate(pages, 1):
        drawing.page(f"{arguments.out}-{number:02}.png", part)
    write(f"{arguments.out}: {len(rows)} borrowed glyphs, {len(pages)} pages")


if __name__ == "__main__":
    main()
