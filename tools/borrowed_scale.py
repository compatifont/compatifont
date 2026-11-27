"""borrowed_scale.py OFFICE MAIN BORROWED...: the one uniform factor of each borrowed font of an
open font, measured on the Office face. Each code point that the Office face OFFICE maps and the
main base MAIN does not goes to the first face of BORROWED that maps it; for each borrowed face,
the factor is the median over its code points of the Office glyph's ink height over the borrowed
glyph's, both in em, of the code points whose glyphs have ink in both. Prints for each borrowed
face the code points that it gives, how many have ink in both, the factor and the quartiles of
the ratios, which show how far one factor fits them all; never a size of the Office face.

`uv run python3 -I -B tools/borrowed_scale.py OFFICE MAIN BORROWED...`
"""

import argparse
import os
import statistics
from collections.abc import Sequence
from typing import Any

from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont


class Face:
    """A face's character map and the ink heights of its glyphs in em."""

    def __init__(self, path: str) -> None:
        self.font = TTFont(path, lazy=True)
        self.cmap: dict[int, str] = self.font.getBestCmap() or {}
        head: Any = self.font["head"]
        self.em: int = head.unitsPerEm
        self.glyphs = self.font.getGlyphSet()

    def height(self, code: int) -> float | None:
        """The ink height of the glyph of `code` in em, or None without ink."""
        pen = BoundsPen(self.glyphs)
        self.glyphs[self.cmap[code]].draw(pen)
        if pen.bounds is None or pen.bounds[3] == pen.bounds[1]:
            return None
        return (pen.bounds[3] - pen.bounds[1]) / self.em


def given(office: Face, main: Face, borrowed: Sequence[Face]) -> list[list[int]]:
    """For each borrowed face, the code points that it gives: those of `office` that `main` and
    every earlier borrowed face lack."""
    left = sorted(set(office.cmap) - set(main.cmap))
    found = []
    for face in borrowed:
        found.append([code for code in left if code in face.cmap])
        left = [code for code in left if code not in face.cmap]
    return found


def ratios(office: Face, face: Face, codes: Sequence[int]) -> dict[int, float]:
    """The ratio of each code point of `codes` whose glyphs have ink in both faces."""
    found = {}
    for code in codes:
        mine, theirs = office.height(code), face.height(code)
        if mine is not None and theirs is not None:
            found[code] = mine / theirs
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
    arguments = parser.parse_args(argv)
    office, main_base = Face(arguments.office), Face(arguments.main)
    faces = [Face(path) for path in arguments.borrowed]
    print("face\tgiven\twith ink\tfactor\tquartiles")
    given_codes = given(office, main_base, faces)
    if arguments.shared:
        given_codes = [sorted(set(office.cmap) & set(face.cmap)) for face in faces]
    for path, face, codes in zip(arguments.borrowed, faces, given_codes, strict=True):
        found = ratios(office, face, codes)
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
