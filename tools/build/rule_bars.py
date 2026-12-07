"""`rule_bars.py OUT OFFICE FACE --characters U+XXXX[,...]`:
replaces listed horizontal rule and bar characters (such as U+005F, U+002D, U+2013, U+2014, U+2015,
U+2212) in FACE with pure 4-point geometric bars matching OFFICE's bounding box (`xMin`, `yMin`,
`xMax`, `yMax`) and slant (`post.italicAngle` for punctuation bars; upright for math symbols `Sm`
such as U+2212).

Reads only the matched glyph's bounding box and face italic angle, never closed outline coordinates.
Writes the modified face to OUT and beside it `FACE.bars.tsv` (`glyph`, `code`, `xMin`, `yMin`,
`xMax`, `yMax`, `dx`) for `outline_check.py --bars`.
"""

import argparse
import array
import math
import os
import sys
import unicodedata
from collections.abc import Sequence
from typing import Any

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from borrowed_glyphs import parse_codes, units_per_em
from open_draft import clone_glyph

Point = tuple[int, int, int]


def bar_contour(x0: int, y0: int, x1: int, y1: int, dx: int = 0) -> list[Point]:
    """Clockwise 4-point bar contour spanning `(x0, y0)-(x1, y1)` with horizontal slant `dx`."""
    return [(x0, y0, 1), (x0 + dx, y1, 1), (x1, y1, 1), (x1 - dx, y0, 1)]


def bar_glyph(x0: int, y0: int, x1: int, y1: int, dx: int = 0) -> Glyph:
    """A simple TrueType glyph holding the pure 4-point bar contour `(x0, y0)-(x1, y1)`."""
    glyph = Glyph()
    glyph.numberOfContours = 1
    glyph.coordinates = GlyphCoordinates([(x, y) for x, y, _ in bar_contour(x0, y0, x1, y1, dx)])
    glyph.flags = array.array("B", [1, 1, 1, 1])
    glyph.endPtsOfContours = [3]
    glyph.program = Program()
    return glyph


def office_box(office: TTFont, code: int, upem: int) -> tuple[int, int, int, int] | None:
    """Bounding box `(xMin, yMin, xMax, yMax)` of `code` in `office`, scaled to `upem`."""
    name = (office.getBestCmap() or {}).get(code)
    if name is None:
        return None
    glyf: Any = office["glyf"]
    glyph = glyf[name]
    if glyph.numberOfContours == 0:
        return None
    glyph.recalcBounds(glyf)
    scale = upem / units_per_em(office)
    x0 = round(glyph.xMin * scale)
    y0 = round(glyph.yMin * scale)
    x1 = round(glyph.xMax * scale)
    y1 = round(glyph.yMax * scale)
    return (x0, y0, x1, y1) if x1 > x0 and y1 > y0 else None


def slant_dx(code: int, width: int, height: int, italic_angle: float) -> int:
    """Horizontal shear in font units for `code`: math symbols stay upright; punctuation slants."""
    if italic_angle == 0 or unicodedata.category(chr(code)) == "Sm":
        return 0
    dx = round(height * math.tan(math.radians(abs(italic_angle))))
    return dx if 0 < dx < width else 0


def target_glyph_name(face: TTFont, code: int, cmap: dict[int, str], shared: set[str]) -> str:
    """The glyph name for `code` in `face`, cloning it first if shared with another code point."""
    name = cmap[code]
    if name in shared:
        return clone_glyph(face, name, code)
    return name


def apply_bars(face: TTFont, office: TTFont, characters: frozenset[int]) -> list[str]:
    """Replaces every mapped character in `characters` with a pure 4-point bar matching `office`."""
    cmap = dict(face.getBestCmap() or {})
    office_cmap = office.getBestCmap() or {}
    by_glyph: dict[str, set[str | None]] = {}
    for code, glyph_name in cmap.items():
        by_glyph.setdefault(glyph_name, set()).add(office_cmap.get(code))
    shared = {name for name, office_names in by_glyph.items() if len(office_names) > 1}
    upem = units_per_em(face)
    italic_angle = float(getattr(office["post"], "italicAngle", 0.0))
    glyf: Any = face["glyf"]
    hmtx: Any = face["hmtx"]
    lines: list[str] = []
    for code in sorted(characters):
        if code not in cmap:
            continue
        box = office_box(office, code, upem)
        if box is None:
            continue
        x0, y0, x1, y1 = box
        dx = slant_dx(code, x1 - x0, y1 - y0, italic_angle)
        name = target_glyph_name(face, code, cmap, shared)
        glyph = bar_glyph(x0, y0, x1, y1, dx)
        glyph.recalcBounds(glyf)
        glyf[name] = glyph
        hmtx.metrics[name] = (hmtx.metrics[name][0], x0)
        lines.append(f"{name}\t{code:04X}\t{x0}\t{y0}\t{x1}\t{y1}\t{dx}")
    return lines


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="rule_bars.py")
    parser.add_argument("out")
    parser.add_argument("office")
    parser.add_argument("face")
    parser.add_argument("--characters", required=True, metavar="CODES")
    arguments = parser.parse_args(argv)
    face, office = TTFont(arguments.face), TTFont(arguments.office)
    lines = apply_bars(face, office, parse_codes(arguments.characters))
    os.makedirs(arguments.out, exist_ok=True)
    target = os.path.join(arguments.out, os.path.basename(arguments.face))
    face.save(target)
    with open(target + ".bars.tsv", "w") as file:
        file.write("".join(line + "\n" for line in lines))
    print(f"{os.path.basename(target)}: {len(lines)} pure bars")


if __name__ == "__main__":
    main()
