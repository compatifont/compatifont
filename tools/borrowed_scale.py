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

With `--fit`, it prints for each borrowed face the factor on both axes and, at each, the mean ink
that its glyphs and the Office glyphs do not share, as a share of the Office glyph's ink, each
glyph placed as the build places it (`build/unsqueezed_fit.py`), and the axis to take: the height,
unless the width's factor leaves at least FIT_MARGIN less ink unshared, as for a font whose design
draws a character wider than the Office font does, such as Noto Sans Malayalam's digits against
Segoe UI's, which run past their advance at the height's factor. `--fit` reads plain files only;
for an italic style that the build slants a borrowed font for, give the slanted faces of the
build's step 2a.

`uv run python3 -I -B tools/borrowed_scale.py OFFICE MAIN BORROWED... [--shared] [--range R]
[--axis height|width] [--each] [--fit]`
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

FIT_MARGIN = 0.05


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


def unshared(office: str, borrowed: str, codes: Sequence[int], factor: float) -> float:
    """The mean share of the Office glyph's ink that the glyph of each of `codes` in `borrowed`,
    scaled by `factor`, and the Office glyph do not share, each at the build's place."""
    # Imported here, so that only `--fit` needs FreeType and NumPy.
    from ink_overlap import COARSE
    from ink_overlap import Face as Drawn
    from unsqueezed_fit import share

    theirs, ours = Drawn(office, COARSE), Drawn(borrowed, round(COARSE * factor))
    shares = []
    for code in codes:
        ink = theirs.ink(code)
        if ink is not None:
            shares.append(share(ink, ours.ink(code)))
    return sum(shares) / len(shares)


def fit_line(office: Face, path: str, face: Face, codes: Sequence[int], office_path: str) -> str:
    """The line of `--fit` for one borrowed face."""
    heights, widths = ratios(office, face, codes), ratios(office, face, codes, "width")
    shared = sorted(set(heights) & set(widths))
    name = os.path.basename(path)
    if len(shared) < 2:
        return f"{name}\t{len(codes)}\t{len(shared)}\t-\t-\t-\t-\t-"
    by_height = round(statistics.median(heights[code] for code in shared), 3)
    by_width = round(statistics.median(widths[code] for code in shared), 3)
    left_height = unshared(office_path, path, shared, by_height)
    left_width = unshared(office_path, path, shared, by_width)
    axis = "width" if left_width <= left_height - FIT_MARGIN else "height"
    return (
        f"{name}\t{len(codes)}\t{len(shared)}\t{by_height:.3f}\t{left_height:.3f}\t"
        f"{by_width:.3f}\t{left_width:.3f}\t{axis}"
    )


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
    parser.add_argument("--fit", action="store_true", help="both axes and the ink that each leaves")
    arguments = parser.parse_args(argv)
    if arguments.fit and any("#" in path for path in [arguments.office, *arguments.borrowed]):
        raise SystemExit("--fit reads plain files, not a face of a collection")
    office, main_base = Face(arguments.office), Face(arguments.main)
    faces = [Face(path) for path in arguments.borrowed]
    if arguments.fit:
        print("face\tgiven\twith ink\theight\tunshared\twidth\tunshared\taxis")
    else:
        print("face\tgiven\twith ink\tfactor\tquartiles")
    given_codes = given(office, main_base, faces)
    if arguments.shared:
        given_codes = [sorted(set(office.cmap) & set(face.cmap)) for face in faces]
    if arguments.range:
        wanted = ranges(arguments.range)
        given_codes = [[code for code in codes if code in wanted] for codes in given_codes]
    for path, face, codes in zip(arguments.borrowed, faces, given_codes, strict=True):
        if arguments.fit:
            print(fit_line(office, path, face, codes, arguments.office))
        else:
            print(factor_lines(office, path, face, codes, arguments), end="")


def factor_lines(
    office: Face, path: str, face: Face, codes: Sequence[int], arguments: argparse.Namespace
) -> str:
    """The line of one borrowed face's factor, with `--each` each code point's ratio after it."""
    found = ratios(office, face, codes, arguments.axis)
    name = os.path.basename(path)
    if len(found) < 2:
        return f"{name}\t{len(codes)}\t{len(found)}\t-\t-\n"
    values = list(found.values())
    low, _, high = statistics.quantiles(values, n=4)
    factor = statistics.median(values)
    lines = f"{name}\t{len(codes)}\t{len(found)}\t{factor:.3f}\t{low:.3f}..{high:.3f}\n"
    if arguments.each:
        lines += "".join(f"\tU+{code:04X}\t{ratio:.3f}\n" for code, ratio in found.items())
    return lines


if __name__ == "__main__":
    main()
