"""unsqueezed_fit.py OFFICE KEPT SQUEEZED [OFFICE KEPT SQUEEZED...] [--codes U+XXXX,...]: for a
base squeezed across, as Arimo Narrow CF's, which characters' glyphs cover the Office glyph better
at their own width than squeezed.

Each face of a triple is drawn unhinted at 240 pixels per em, as `ink_overlap.py` draws it: the
Office face, the base face at its own width (`base_faces.py` without --squeeze) and the base face
squeezed (`base_faces.py --squeeze` without --unsqueezed). For each character that the three map,
or each of --codes, the measure is the ink that the base glyph and the Office glyph do not share,
as a share of the Office glyph's ink, with the base glyph placed as the build places it: its ink
box centered on the Office glyph's (`ink_centers.py`) and then moved sideways to its best place
within 0.1 em (`ink_overlap.py`). Prints for each Office face the characters whose glyph at its
own width leaves less ink unshared than squeezed, each with both shares, and then a line with their
count; nothing of the Office glyphs but these shares.

`uv run -q --with fonttools --with freetype-py --with numpy python3 -I -B unsqueezed_fit.py ...`
"""

import os
import sys
from collections.abc import Sequence
from typing import NamedTuple

from fontTools.ttLib import TTFont

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ink_overlap import COARSE, REACH, Face, Ink, cmap_of, level_areas


class Fit(NamedTuple):
    """The unshared ink of a character's glyph at its own width and squeezed, as shares."""

    code: int
    kept: float
    squeezed: float


def share(office: Ink, ours: Ink | None) -> float:
    """The ink that `ours` at its best place near the Office glyph's ink center and `office` do
    not share, as a share of the Office glyph's ink; the whole of both without ink of ours."""
    if ours is None:
        return 1.0
    middle = round(office.left + office.levels.shape[1] / 2 - ours.left - ours.levels.shape[1] / 2)
    reach = round(REACH * COARSE)
    shifts = range(middle - reach, middle + reach + 1)
    return float(level_areas(office, ours, shifts).min()) / office.total


def fits(office: str, kept: str, squeezed: str, codes: Sequence[int] | None) -> list[Fit]:
    """The fit of each character of `codes`, or of each character that the three faces map."""
    paths = (office, kept, squeezed)
    faces = [Face(path, COARSE) for path in paths]
    if codes is None:
        mapped = [set(cmap_of(TTFont(path))) for path in paths]
        codes = sorted(set.intersection(*mapped))
    found = []
    for code in codes:
        ink = faces[0].ink(code)
        if ink is None or ink.total == 0:
            continue
        found.append(Fit(code, share(ink, faces[1].ink(code)), share(ink, faces[2].ink(code))))
    return found


def main(argv: Sequence[str] | None = None) -> None:
    arguments = list(sys.argv[1:] if argv is None else argv)
    codes = None
    if "--codes" in arguments:
        at = arguments.index("--codes")
        if at + 1 >= len(arguments):
            sys.exit(__doc__)
        codes = [int(code.removeprefix("U+"), 16) for code in arguments[at + 1].split(",")]
        del arguments[at : at + 2]
    if not arguments or len(arguments) % 3:
        sys.exit(__doc__)
    for at in range(0, len(arguments), 3):
        office, kept, squeezed = arguments[at : at + 3]
        better = [fit for fit in fits(office, kept, squeezed, codes) if fit.kept < fit.squeezed]
        print(os.path.basename(office))
        for fit in better:
            print(f"  U+{fit.code:04X}\tkept {fit.kept:.3f}\tsqueezed {fit.squeezed:.3f}")
        print(f"  {len(better)} characters fit better at their own width")


if __name__ == "__main__":
    main()
