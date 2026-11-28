"""added_glyphs.py OUT FACE --font NAME PATTERN CHARACTERS...: gives a face characters that its
Office face lacks, each as a new glyph with the outline and the advance of an open font of the
same units per em.

FACE is a face of a draft after its device tables and moves. For each `--font` option in order,
each character of CHARACTERS (code points in the form U+2713, separated by commas) that FACE does
not map yet gets a new glyph: the font's glyph for the character, its components decomposed, not
scaled and not moved, with the font's advance and left side bearing. PATTERN is the font's file
with `{}` for the style (Regular, Bold, Italic or BoldItalic), the end of FACE's file name. The step
exits when the font has other units per em than FACE, since an outline is never scaled, or when it
lacks a character. Each new glyph is mapped in each Unicode subtable of `cmap`. Where FACE has
`hdmx`, the glyph's width at each size is its advance at that size, rounded, and where it has
`LTSH`, its yPel is 1: the draft has no hinting, so its widths are linear at every size.

Writes the face to OUT under its file name and FACE.added.tsv beside it, one line per glyph in
the columns of `borrowed_glyphs.py`: the glyph's name, its character, the font's name, the font's
glyph, the factor 1.0 and the move 0, which `outline_check.py --borrowed` checks.

`uv run -q --with fonttools python3 -I -B added_glyphs.py OUT FACE --font Inter
FOLDER/Inter-{}.ttf U+2713,U+2756`
"""

import argparse
import os
import sys
from collections.abc import Sequence
from typing import Any

from fontTools.ttLib import TTFont

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from borrowed_glyphs import scaled, style_of, units_per_em


def characters_of(text: str) -> list[int]:
    """The code points of a list such as `U+2713,U+2756`."""
    found = []
    for item in text.split(","):
        if not item.startswith("U+"):
            raise SystemExit(f"{item!r}: not a code point in the form U+2713")
        found.append(int(item.removeprefix("U+"), 16))
    return found


def free_name(face: TTFont, name: str) -> str:
    """`name`, or `name.N` with the lowest N that the face does not use yet."""
    order = set(face.getGlyphOrder())
    found, number = name, 0
    while found in order:
        number += 1
        found = f"{name}.{number}"
    return found


def device_rows(face: TTFont, name: str, advance: int) -> None:
    """Gives the new glyph `name` its rows of `hdmx` and `LTSH` where the face has them: its
    advance at each size, rounded, and a yPel of 1, since the draft has no hinting."""
    if "hdmx" in face:
        hdmx: Any = face["hdmx"]
        em = units_per_em(face)
        for size, widths in hdmx.hdmx.items():
            widths[name] = int(advance * size / em + 0.5)
    if "LTSH" in face:
        ltsh: Any = face["LTSH"]
        ltsh.yPels[name] = 1


def named_widths(face: TTFont) -> None:
    """Turns the widths of the face's `hdmx`, a list by glyph ID, into a mapping by name, which
    takes a new glyph too."""
    if "hdmx" in face:
        hdmx: Any = face["hdmx"]
        order = face.getGlyphOrder()
        for size, widths in list(hdmx.hdmx.items()):
            hdmx.hdmx[size] = {glyph_name: widths[glyph_name] for glyph_name in order}


def add(face: TTFont, font: TTFont, font_name: str, code: int) -> str:
    """Adds the glyph of `code` from `font` to `face`; returns the line of the list."""
    their = (font.getBestCmap() or {}).get(code)
    if their is None:
        raise SystemExit(f"{font_name} does not map U+{code:04X}")
    name = free_name(face, their)
    glyph = scaled(font, their, 1.0)
    glyf: Any = face["glyf"]
    glyph.recalcBounds(glyf)
    named_widths(face)
    order = [*face.getGlyphOrder(), name]
    face.setGlyphOrder(order)
    glyf.setGlyphOrder(order)
    glyf.glyphs[name] = glyph
    hmtx: Any = face["hmtx"]
    font_hmtx: Any = font["hmtx"]
    advance, side = font_hmtx.metrics[their]
    hmtx.metrics[name] = (advance, side)
    cmap: Any = face["cmap"]
    for table in cmap.tables:
        if table.isUnicode() and (code <= 0xFFFF or table.format in (12, 13)):
            table.cmap[code] = name
    device_rows(face, name, advance)
    return f"{name}\t{code:04X}\t{font_name}\t{their}\t1.0\t0"


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="added_glyphs.py")
    parser.add_argument("out")
    parser.add_argument("face")
    parser.add_argument(
        "--font", nargs=3, action="append", default=[], metavar=("NAME", "PATTERN", "CHARACTERS")
    )
    arguments = parser.parse_args(argv)
    face = TTFont(arguments.face)
    style = style_of(arguments.face)
    lines = []
    for font_name, pattern, characters in arguments.font:
        font = TTFont(pattern.format(style))
        if units_per_em(font) != units_per_em(face):
            raise SystemExit(
                f"{font_name}: {units_per_em(font)} units per em, not the face's "
                f"{units_per_em(face)}; an outline is never scaled"
            )
        mapped = face.getBestCmap() or {}
        lines += [
            add(face, font, font_name, code)
            for code in characters_of(characters)
            if code not in mapped
        ]
    os.makedirs(arguments.out, exist_ok=True)
    target = os.path.join(arguments.out, os.path.basename(arguments.face))
    face.save(target)
    with open(target + ".added.tsv", "w") as file:
        file.write("".join(line + "\n" for line in lines))
    print(f"{os.path.basename(target)}: {len(lines)} added")


if __name__ == "__main__":
    main()
