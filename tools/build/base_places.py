"""base_places.py OUT BASE FACE... [--office OFFICE...]: gives each glyph of a face, whose advance
is its base glyph's, the base glyph's own place across, for a base whose advances are the Office
font's while its design is another (Cousine for Courier New); with --office, only to the glyphs that
cover the Office glyph's ink better there.

Steps 2 and 5 of the build move each glyph toward the Office glyph's ink: its left edge to the
Office left side bearing, then to its best cover of the Office ink. For a base of the same design
these moves are small. For a base of another design, such as Cousine's wide letters against
Courier New's thin ones, they take ink out of the glyph's advance into the next character's. This
step moves each glyph outside the Arabic that has an outline, whose name the base has and whose
advance is the base glyph's, back sideways, so that its left edge is the base glyph's left edge. A
glyph of another advance (a combining mark that the base draws with no advance) and a glyph that
the base lacks (a borrowed glyph) keep the place that the steps gave. Nothing moves up or down,
and no advance changes.

With --office (`places = "closer"` in a recipe), OFFICE is the Office face of each FACE, in the
same order, and a glyph goes back only when its ink at the base glyph's place leaves less of the
Office glyph's ink unshared than at the place that the moves gave (the share of `ink_overlap.py`);
a glyph of a character that the Office face, the face or the base does not map, or that has no ink
in one of them, stays. This is for a base of the same advances whose design differs from the Office
font's in a few glyphs only: step 2 puts the left edge of Gelasio's ß at the left edge of the long
tail of Georgia's Bold Italic ß, further than step 5 reaches back, and its ink covers Georgia's
half as well as at Gelasio's own place.

BASE is the folder of the base's faces: the face of FACE's style is the file whose name ends in
-STYLE.ttf. Writes each face to OUT under its own file name and prints per face the count of the
glyphs moved.

`uv run -q --with fonttools --with freetype-py --with numpy python3 -I -B base_places.py OUT BASE
FACE... [--office OFFICE...]`
"""

import argparse
import glob
import os
import sys
from collections.abc import Callable, Sequence
from typing import Any

from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from borrowed_glyphs import style_of
from ink_centers import ARABIC_PART, shift_glyph
from ink_overlap import Pair, cmap_of


def x_bounds(font: TTFont, name: str) -> tuple[int, int] | None:
    """The `(xMin, xMax)` of the ink of glyph `name`, components decomposed; none without ink."""
    glyph_set = font.getGlyphSet()
    pen = BoundsPen(glyph_set)
    glyph_set[name].draw(pen)
    return None if pen.bounds is None else (round(pen.bounds[0]), round(pen.bounds[2]))


def left_edge(font: TTFont, name: str) -> int | None:
    """The left edge of the ink of glyph `name`, its components decomposed; none without ink."""
    bounds = x_bounds(font, name)
    return None if bounds is None else bounds[0]


def base_path(folder: str, face: str) -> str:
    """The file of the base face of the style of `face` in `folder`."""
    style = style_of(face)
    found = sorted(glob.glob(os.path.join(glob.escape(folder), f"*-{style}.ttf")))
    if len(found) != 1:
        raise SystemExit(f"{folder}: {len(found)} faces of the style {style}, not one")
    return found[0]


def closer(office: str, path: str, base: str) -> Callable[[str], bool]:
    """Whether the glyph `name` of the face at `path` covers the Office face's ink better at the
    base's place: the share of the Office glyph's ink left unshared at the base glyph's place is
    smaller than at the glyph's own place."""
    pair, base_pair = Pair.of(office, path), Pair.of(office, base)
    codes: dict[str, int] = {}
    for code, name in sorted(cmap_of(TTFont(path, lazy=True)).items(), reverse=True):
        codes[name] = code
    base_names = cmap_of(TTFont(base, lazy=True))

    def better(name: str) -> bool:
        code = codes.get(name)
        if code is None or base_names.get(code) != name:
            return False
        inks = (pair.office[0].ink(code), pair.draft[0].ink(code), base_pair.draft[0].ink(code))
        if any(ink is None for ink in inks):
            return False
        return base_pair.area(code) < pair.area(code)

    return better


def place(face: TTFont, base: TTFont, back: Callable[[str], bool] = lambda _name: True) -> int:
    """Moves each glyph of `face` that keeps its base glyph's advance and that `back` names to the
    base glyph's left edge, simple glyphs before composites, and keeps each other glyph at its own
    left edge when its components move; returns the count of glyphs moved to the base's edge."""
    glyf: Any = face["glyf"]
    hmtx: Any = face["hmtx"]
    base_hmtx: Any = base["hmtx"]
    targets: dict[str, tuple[int, int]] = {}
    for name in face.getGlyphOrder():
        if (
            name not in base_hmtx.metrics
            or ARABIC_PART.match(name)
            or hmtx[name][0] != base_hmtx[name][0]
        ):
            continue
        ours, theirs = left_edge(face, name), left_edge(base, name)
        if ours is not None and theirs is not None:
            targets[name] = (theirs if ours == theirs or back(name) else ours, theirs)
    moved = 0
    for composite in (False, True):
        for name, (target, theirs) in targets.items():
            ours = left_edge(face, name)
            if glyf[name].isComposite() != composite or ours is None or ours == target:
                continue
            shift_glyph(face, name, target - ours)
            moved += target == theirs
    return moved


def balanced_target(
    face_bounds: tuple[int, int],
    face_adv: int,
    base_bounds: tuple[int, int],
    base_adv: int,
) -> int:
    """Target left edge preserving the base glyph's sidebearing asymmetry inside `face_adv`."""
    width = face_bounds[1] - face_bounds[0]
    new_sb = face_adv - width
    if new_sb < 0:
        return round(new_sb * 0.5)
    base_lsb = base_bounds[0]
    base_rsb = base_adv - base_bounds[1]
    target = round(0.5 * (new_sb + base_lsb - base_rsb))
    return max(0, min(new_sb, target))


def place_balanced(face: TTFont, base: TTFont) -> int:
    """Moves each non-Arabic glyph with a base outline to preserve its base sidebearing balance
    inside its new advance width (or centered if wider than its advance)."""
    glyf: Any = face["glyf"]
    hmtx: Any = face["hmtx"]
    base_hmtx: Any = base["hmtx"]
    targets: dict[str, int] = {}
    for name in face.getGlyphOrder():
        if name not in base_hmtx.metrics or ARABIC_PART.match(name) or hmtx[name][0] <= 0:
            continue
        ours, theirs = x_bounds(face, name), x_bounds(base, name)
        if ours is not None and theirs is not None:
            targets[name] = balanced_target(ours, hmtx[name][0], theirs, base_hmtx[name][0])
    moved = 0
    for composite in (False, True):
        for name, target in targets.items():
            ours = left_edge(face, name)
            if glyf[name].isComposite() != composite or ours is None or ours == target:
                continue
            shift_glyph(face, name, target - ours)
            moved += 1
    return moved


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="base_places.py")
    parser.add_argument("out")
    parser.add_argument("base")
    parser.add_argument("faces", nargs="+")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--office", nargs="+")
    mode.add_argument("--balanced", action="store_true")
    arguments = parser.parse_args(argv)
    if arguments.office is not None and len(arguments.office) != len(arguments.faces):
        raise SystemExit("give one Office face for each face")
    os.makedirs(arguments.out, exist_ok=True)
    for index, path in enumerate(arguments.faces):
        base = base_path(arguments.base, path)
        face = TTFont(path)
        if arguments.balanced:
            moved = place_balanced(face, TTFont(base))
        elif arguments.office is None:
            moved = place(face, TTFont(base))
        else:
            moved = place(face, TTFont(base), closer(arguments.office[index], path, base))
        face.save(os.path.join(arguments.out, os.path.basename(path)))
        print(f"{os.path.basename(path)}: {moved} glyphs at their base's place")


if __name__ == "__main__":
    main()
