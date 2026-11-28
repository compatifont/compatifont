"""borrowed_scale.py OFFICE MAIN BORROWED...: the one uniform factor of each borrowed font of an
open font, measured on the Office face. Each code point that the Office face OFFICE maps and the
main base MAIN does not goes to the first face of BORROWED that maps it; for each borrowed face,
the factor is the median over its code points of the Office glyph's ink height over the borrowed
glyph's, both in em, of the code points whose glyphs have ink in both. Prints for each borrowed
face the code points that it gives, how many have ink in both, the factor and the quartiles of
the ratios, which show how far one factor fits them all; never a size of the Office face. With
`--range FROM-TO,...` (hexadecimal) only the code points of those ranges count, and with
`--axis width` the ratios are of the ink widths. Each face is a file, or a face of a collection
as `FILE#N`, as in a recipe.

`uv run python3 -I -B tools/borrowed_scale.py OFFICE MAIN BORROWED... [--shared] [--range R]
[--axis height|width] [--each]`
"""

import argparse
import os
import statistics
import sys
from collections.abc import Sequence
from typing import Any

from fontTools.pens.boundsPen import BoundsPen

# The reader of faces is in `tools/build`, which `python3 -I` leaves off the path of imports.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "build"))
from face_file import open_face


class Face:
    """A face's character map and the ink heights of its glyphs in em."""

    def __init__(self, path: str) -> None:
        self.font = open_face(path, lazy=True)
        self.cmap: dict[int, str] = self.font.getBestCmap() or {}
        head: Any = self.font["head"]
        self.em: int = head.unitsPerEm
        self.glyphs = self.font.getGlyphSet()

    def height(self, code: int, axis: str = "height") -> float | None:
        """The ink height (or with `axis` "width" the ink width) of the glyph of `code` in em, or
        None without ink."""
        pen = BoundsPen(self.glyphs)
        self.glyphs[self.cmap[code]].draw(pen)
        if pen.bounds is None:
            return None
        low, high = (pen.bounds[0], pen.bounds[2]) if axis == "width" else pen.bounds[1::2]
        return (high - low) / self.em if high != low else None


def given(office: Face, main: Face, borrowed: Sequence[Face]) -> list[list[int]]:
    """For each borrowed face, the code points that it gives: those of `office` that `main` and
    every earlier borrowed face lack."""
    left = sorted(set(office.cmap) - set(main.cmap))
    found = []
    for face in borrowed:
        found.append([code for code in left if code in face.cmap])
        left = [code for code in left if code not in face.cmap]
    return found


def ratios(
    office: Face, face: Face, codes: Sequence[int], axis: str = "height"
) -> dict[int, float]:
    """The ratio of each code point of `codes` whose glyphs have ink in both faces."""
    found = {}
    for code in codes:
        mine, theirs = office.height(code, axis), face.height(code, axis)
        if mine is not None and theirs is not None:
            found[code] = mine / theirs
    return found


def ranges(text: str) -> set[int]:
    """The code points of the ranges FROM-TO,... in hexadecimal."""
    found: set[int] = set()
    for part in text.split(","):
        low, _, high = part.partition("-")
        found |= set(range(int(low, 16), int(high or low, 16) + 1))
    return found


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("office")
    parser.add_argument("main")
    parser.add_argument("borrowed", nargs="+")
    parser.add_argument("--each", action="store_true", help="also each code point's ratio")
    parser.add_argument(
        "--shared",
        action="store_true",
        help="over every code point that the Office face and the borrowed face both map",
    )
    parser.add_argument("--range", help="only the code points of FROM-TO,... in hexadecimal")
    parser.add_argument("--axis", choices=("height", "width"), default="height")
    arguments = parser.parse_args(argv)
    office, main_base = Face(arguments.office), Face(arguments.main)
    faces = [Face(path) for path in arguments.borrowed]
    print("face\tgiven\twith ink\tfactor\tquartiles")
    given_codes = given(office, main_base, faces)
    if arguments.shared:
        given_codes = [sorted(set(office.cmap) & set(face.cmap)) for face in faces]
    if arguments.range:
        wanted = ranges(arguments.range)
        given_codes = [[code for code in codes if code in wanted] for codes in given_codes]
    for path, face, codes in zip(arguments.borrowed, faces, given_codes, strict=True):
        found = ratios(office, face, codes, arguments.axis)
        name = os.path.basename(path)
        if len(found) < 2:
            print(f"{name}\t{len(codes)}\t{len(found)}\t-\t-")
            continue
        values = list(found.values())
        low, _, high = statistics.quantiles(values, n=4)
        factor = statistics.median(values)
        print(f"{name}\t{len(codes)}\t{len(found)}\t{factor:.3f}\t{low:.3f}..{high:.3f}")
        if arguments.each:
            print(
                "".join(f"\tU+{code:04X}\t{ratio:.3f}\n" for code, ratio in found.items()), end=""
            )


if __name__ == "__main__":
    main()
