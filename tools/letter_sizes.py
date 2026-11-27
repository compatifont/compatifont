"""letter_sizes.py FACE...: how large each face draws its letters, to choose a base whose borrowed
glyphs keep their size beside the first face's: the cap height (the top of H's ink), the
x-height (the top of x's ink) and the stem (the width of l's ink), each in units of an em of
2048, and each face's share of the first face's in percent.

`uv run python3 -I -B tools/letter_sizes.py FACE...`
"""

import argparse
import os
from collections.abc import Sequence
from typing import Any

from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

EM = 2048
# The measure of each size: its letter and which side of the letter's ink box gives it.
SIZES = (("cap", "H", "top"), ("x-height", "x", "top"), ("stem", "l", "width"))


def ink(font: TTFont, character: str) -> tuple[float, float, float, float]:
    """The ink box (x min, y min, x max, y max) of the glyph of `character`."""
    glyphs = font.getGlyphSet()
    pen = BoundsPen(glyphs)
    glyphs[(font.getBestCmap() or {})[ord(character)]].draw(pen)
    if pen.bounds is None:
        raise SystemExit(f"{character!r} has no ink")
    return pen.bounds


def sizes(path: str) -> dict[str, float]:
    """Each size of the face at `path`, in units of an em of 2048."""
    font = TTFont(path, lazy=True)
    head: Any = font["head"]
    scale = EM / head.unitsPerEm
    found = {}
    for name, character, side in SIZES:
        left, _, right, top = ink(font, character)
        found[name] = (top if side == "top" else right - left) * scale
    return found


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("faces", nargs="+")
    arguments = parser.parse_args(argv)
    measured = [(os.path.basename(path), sizes(path)) for path in arguments.faces]
    first = measured[0][1]
    print("face\t" + "\t".join(name for name, _, _ in SIZES))
    for face, found in measured:
        cells = (
            f"{found[name]:.0f} ({100 * found[name] / first[name]:.1f} %)" for name, _, _ in SIZES
        )
        print(face + "\t" + "\t".join(cells))


if __name__ == "__main__":
    main()
