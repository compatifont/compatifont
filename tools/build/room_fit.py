"""room_fit.py OUT OFFICE FACE [--list LIST...]: keeps the ink of each glyph that the lists name
inside its room, so that it reaches no further into the character before or after it than the
Office glyph of its character does. The room is the glyph's advance, widened on each side to the
Office glyph's ink where that ink reaches further.

LIST is a list of the build whose lines start with a glyph's name and its character, such as
FACE.borrowed.tsv of `borrowed_glyphs.py` and FACE.composed.tsv of `letter_parts.py`. A glyph
whose ink fits in its room moves across by the fewest whole units that put its ink inside. A
glyph whose ink is wider than its room is squeezed across: each point's x moves toward the
glyph's leftmost point, to that factor of its distance, rounded to a unit, by the largest factor
of four decimals that makes the ink fit, and then moves as a glyph that fits. Nothing moves up or
down, and no advance changes. A glyph that its character no longer maps, that has no ink or that
is made of components, or whose Office glyph has no ink, stays as it is.

Writes the face to OUT under its file name and FACE.fitted.tsv beside it, one line per glyph that
changed: the glyph's name, its character, the factor (1 for a move only) and the move across,
which `outline_check.py --fitted` checks. Prints the counts.

`uv run -q --with fonttools python3 -I -B room_fit.py OUT OFFICE FACE --list FACE.borrowed.tsv`
"""

import argparse
import math
import os
from collections.abc import Sequence
from typing import Any

from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

# The factors are cut to this many decimals, so that the list gives the exact factor again.
DECIMALS = 4


def ink(font: TTFont, name: str) -> tuple[float, float] | None:
    """The left and right edge of the ink of the glyph `name`, or None without ink."""
    pen = BoundsPen(font.getGlyphSet())
    font.getGlyphSet()[name].draw(pen)
    return None if pen.bounds is None else (pen.bounds[0], pen.bounds[2])


def squeezed(points: Sequence[tuple[float, float]], factor: float) -> list[tuple[float, float]]:
    """`points` with each x moved toward the leftmost x, to `factor` of its distance, rounded."""
    left = min(x for x, _ in points)
    return [(left + round((x - left) * factor), y) for x, y in points]


def room(face: TTFont, office: TTFont, name: str, code: int) -> tuple[float, float] | None:
    """The room of the glyph `name` of `code`: its advance, widened to the Office ink."""
    other = (office.getBestCmap() or {}).get(code)
    found = None if other is None else ink(office, other)
    if found is None:
        return None
    hmtx: Any = face["hmtx"]
    return min(0, found[0]), max(hmtx.metrics[name][0], found[1])


def fit(face: TTFont, name: str, space: tuple[float, float]) -> tuple[float, int] | None:
    """Fits the glyph `name` into `space`; returns its factor and move, or None when it was
    inside already."""
    glyph: Any = face["glyf"][name]
    edges = ink(face, name)
    if edges is None or glyph.isComposite():
        return None
    original = list(glyph.coordinates)
    width, factor = edges[1] - edges[0], 1.0
    if width > space[1] - space[0]:
        factor = math.floor((space[1] - space[0]) / width * 10**DECIMALS) / 10**DECIMALS
        while True:
            glyph.coordinates = type(glyph.coordinates)(squeezed(original, factor))
            edges = ink(face, name) or edges
            if edges[1] - edges[0] <= space[1] - space[0]:
                break
            factor = round(factor - 10**-DECIMALS, DECIMALS)
    if edges[0] < space[0]:
        move = math.ceil(space[0] - edges[0])
    elif edges[1] > space[1]:
        move = -math.ceil(edges[1] - space[1])
    else:
        move = 0
    if factor == 1 and move == 0:
        return None
    glyph.coordinates.translate((move, 0))
    glyph.recalcBounds(face["glyf"])
    hmtx: Any = face["hmtx"]
    hmtx.metrics[name] = (hmtx.metrics[name][0], glyph.xMin)
    return factor, move


def listed(paths: Sequence[str]) -> dict[str, int]:
    """The glyphs that the lists name, each with its character."""
    found: dict[str, int] = {}
    for path in paths:
        with open(path) as file:
            for line in file:
                fields = line.rstrip("\n").split("\t")
                if len(fields) >= 2 and fields[1]:
                    found.setdefault(fields[0], int(fields[1], 16))
    return found


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="room_fit.py")
    parser.add_argument("out")
    parser.add_argument("office")
    parser.add_argument("face")
    parser.add_argument("--list", action="append", default=[])
    arguments = parser.parse_args(argv)
    face, office = TTFont(arguments.face), TTFont(arguments.office)
    cmap = face.getBestCmap() or {}
    lines, squeezes = [], 0
    for name, code in listed(arguments.list).items():
        space = room(face, office, name, code) if cmap.get(code) == name else None
        done = None if space is None else fit(face, name, space)
        if done is not None:
            factor, move = done
            squeezes += 1 if factor < 1 else 0
            lines.append(f"{name}\t{code:04X}\t{factor:g}\t{move}")
    os.makedirs(arguments.out, exist_ok=True)
    target = os.path.join(arguments.out, os.path.basename(arguments.face))
    face.save(target)
    with open(target + ".fitted.tsv", "w") as file:
        file.write("".join(line + "\n" for line in lines))
    print(f"{os.path.basename(target)}: {len(lines) - squeezes} moved, {squeezes} squeezed")


if __name__ == "__main__":
    main()
