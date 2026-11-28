"""base_places.py OUT BASE FACE...: gives each glyph of a face, whose advance is its base glyph's,
the base glyph's own place across, for a base whose advances are the Office font's while its design
is another (Cousine for Courier New).

Steps 2 and 5 of the build move each glyph toward the Office glyph's ink: its left edge to the
Office left side bearing, then to its best cover of the Office ink. For a base of the same design
these moves are small. For a base of another design, such as Cousine's wide letters against
Courier New's thin ones, they take ink out of the glyph's advance into the next character's. This
step moves each glyph outside the Arabic that has an outline, whose name the base has and whose
advance is the base glyph's, back sideways, so that its left edge is the base glyph's left edge. A
glyph of another advance (a combining mark that the base draws with no advance) and a glyph that
the base lacks (a borrowed glyph) keep the place that the steps gave. Nothing moves up or down,
and no advance changes.

BASE is the folder of the base's faces: the face of FACE's style is the file whose name ends in
-STYLE.ttf. Writes each face to OUT under its own file name and prints per face the count of the
glyphs moved.

`uv run -q --with fonttools python3 -I -B base_places.py OUT BASE FACE...`
"""

import argparse
import glob
import os
import sys
from collections.abc import Sequence
from typing import Any

from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from borrowed_glyphs import style_of
from ink_centers import ARABIC_PART, shift_glyph


def left_edge(font: TTFont, name: str) -> int | None:
    """The left edge of the ink of glyph `name`, its components decomposed; none without ink."""
    glyph_set = font.getGlyphSet()
    pen = BoundsPen(glyph_set)
    glyph_set[name].draw(pen)
    return None if pen.bounds is None else round(pen.bounds[0])


def base_of(folder: str, face: str) -> TTFont:
    """The base face of the style of `face` in `folder`."""
    style = style_of(face)
    found = sorted(glob.glob(os.path.join(glob.escape(folder), f"*-{style}.ttf")))
    if len(found) != 1:
        raise SystemExit(f"{folder}: {len(found)} faces of the style {style}, not one")
    return TTFont(found[0])


def place(face: TTFont, base: TTFont) -> int:
    """Moves each glyph of `face` that keeps its base glyph's advance to the base glyph's left
    edge, simple glyphs before composites; returns the count of glyphs moved."""
    glyf: Any = face["glyf"]
    hmtx: Any = face["hmtx"]
    base_hmtx: Any = base["hmtx"]
    names = [
        name
        for name in face.getGlyphOrder()
        if name in base_hmtx.metrics
        and not ARABIC_PART.match(name)
        and hmtx[name][0] == base_hmtx[name][0]
    ]
    moved = 0
    for composite in (False, True):
        for name in names:
            if glyf[name].isComposite() != composite:
                continue
            ours, theirs = left_edge(face, name), left_edge(base, name)
            if ours is None or theirs is None or ours == theirs:
                continue
            shift_glyph(face, name, theirs - ours)
            moved += 1
    return moved


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="base_places.py")
    parser.add_argument("out")
    parser.add_argument("base")
    parser.add_argument("faces", nargs="+")
    arguments = parser.parse_args(argv)
    os.makedirs(arguments.out, exist_ok=True)
    for path in arguments.faces:
        base = base_of(arguments.base, path)
        face = TTFont(path)
        moved = place(face, base)
        face.save(os.path.join(arguments.out, os.path.basename(path)))
        print(f"{os.path.basename(path)}: {moved} glyphs at their base's place")


if __name__ == "__main__":
    main()
