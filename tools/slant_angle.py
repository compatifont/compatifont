"""slant_angle.py UPRIGHT ITALIC [--from DEGREES] [--to DEGREES] [--step DEGREES]: how close the
italic face of a closed font is to its upright face slanted, to choose the one angle at which the
build slants an open base that has no italic faces (`build/base_faces.py --slant`). For each angle
from FROM to TO by STEP (0 to 15 by 0.5), over each character that both faces map with ink in
both: the size of the difference between the italic glyph's ink width and the ink width of the
upright glyph slanted to the right by that angle, in units of the faces' em. Prints for each angle
the median of those sizes and how many are 2 units or less, and last the angle of the smallest
median; prints no outline and no other value of the faces.

`uv run python3 -I -B tools/slant_angle.py UPRIGHT ITALIC [--from DEGREES] [--to DEGREES]
[--step DEGREES]`
"""

import argparse
import math
import os
import statistics
import sys
from collections.abc import Mapping, Sequence
from typing import Any

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), "build"))
from borrowed_scale import ranges
from face_file import open_face

# The largest difference, in units of the em, that the output counts as a fit.
CLOSE = 2


def width(glyphs: Mapping[str, Any], name: str, degrees: float = 0) -> float | None:
    """The ink width of the glyph `name` slanted to the right by `degrees`, or None without ink."""
    pen = BoundsPen(glyphs)
    glyphs[name].draw(TransformPen(pen, (1, 0, math.tan(math.radians(degrees)), 1, 0, 0)))
    return None if pen.bounds is None else pen.bounds[2] - pen.bounds[0]


def angles(low: float, high: float, step: float) -> list[float]:
    """The angles from `low` to `high` by `step`, both ends included."""
    return [round(low + index * step, 6) for index in range(round((high - low) / step) + 1)]


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("upright")
    parser.add_argument("italic")
    parser.add_argument("--from", dest="low", type=float, default=0)
    parser.add_argument("--to", dest="high", type=float, default=15)
    parser.add_argument("--step", type=float, default=0.5)
    parser.add_argument("--range", help="only the code points of FROM-TO,... in hexadecimal")
    arguments = parser.parse_args(argv)
    upright, italic = open_face(arguments.upright), open_face(arguments.italic)
    upright_glyphs, italic_glyphs = upright.getGlyphSet(), italic.getGlyphSet()
    upright_map, italic_map = upright.getBestCmap() or {}, italic.getBestCmap() or {}
    shared = set(upright_map) & set(italic_map)
    if arguments.range:
        shared &= ranges(arguments.range)
    pairs = []
    for code in sorted(shared):
        theirs = width(italic_glyphs, italic_map[code])
        if theirs is not None and width(upright_glyphs, upright_map[code]) is not None:
            pairs.append((upright_map[code], theirs))
    if not pairs:
        raise SystemExit("the faces share no character with ink in both")
    print(f"angle\tmedian\twithin {CLOSE}\tcompared")
    best: tuple[float, float] | None = None
    for degrees in angles(arguments.low, arguments.high, arguments.step):
        sizes = [
            abs(theirs - (width(upright_glyphs, name, degrees) or 0)) for name, theirs in pairs
        ]
        median = statistics.median(sizes)
        print(f"{degrees:g}\t{median:.1f}\t{sum(size <= CLOSE for size in sizes)}\t{len(sizes)}")
        if best is None or median < best[1]:
            best = (degrees, median)
    if best is not None:
        print(f"best\t{best[0]:g}")


if __name__ == "__main__":
    main()
