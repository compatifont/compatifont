"""ink_overlap.py measure|apply: how well each draft glyph's ink covers the Office glyph's ink of the
same character, and the sideways move that makes the cover best.

Each glyph is drawn unhinted at its place in its advance. The measure is the area of ink that the
two glyphs do not share (the sum of the gray differences), as a share of the Office glyph's ink.
The best shift is the sideways move, at most 0.1 em, that makes the area smallest: searched in
whole pixels at 240 pixels per em, then refined at 960. Unlike the middle of the ink box, it
follows the strokes that the two glyphs share, so a part that only one of them has (a foot on a
digit one, a longer hook of an f) does not pull the glyph away. Arabic glyphs are left out, as in
ink_centers.py.

`measure OFFICE BEFORE AFTER [OFFICE BEFORE AFTER...] [--top N] [--show CHARS]` prints per face
and script the area of BEFORE, of AFTER and at AFTER's best shift, how many glyphs AFTER makes
better and worse than BEFORE, and how many lie more than 0.01 em from the best shift; then the N
glyphs farthest from it, and the characters of --show (default "f1").

`apply OUT OFFICE DRAFT [OFFICE DRAFT...]` moves each glyph outside Arabic by its best shift, to
the nearest unit: simple glyphs first, then each composite by what it still needs after its
components moved, its components by one offset; with the left side bearing in `hmtx`. Nothing
moves up or down, and no advance, kerning or place changes. Each face is written to OUT under its
own file name.

`uv run -q --with fonttools --with freetype-py --with numpy python3 -I -B ink_overlap.py ...`
"""
import argparse
import os
import sys
import tempfile
from collections import defaultdict

import freetype
import numpy as np
from fontTools.ttLib import TTFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ink_centers import ARABIC_PART, script_of, shift_glyph  # noqa: E402

REACH = 0.1
COARSE, FINE = 240, 960
LIMIT = 0.01


class Face:
    """A face drawn by FreeType, unhinted, at `ppem` pixels per em."""

    def __init__(self, path, ppem):
        self.face = freetype.Face(path)
        self.face.set_pixel_sizes(ppem, ppem)
        self.ppem = ppem

    def ink(self, code):
        """(gray image as floats, left edge, top edge) of a character's glyph, or None without ink."""
        self.face.load_char(chr(code), freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_RENDER)
        slot = self.face.glyph
        bitmap = slot.bitmap
        if bitmap.width == 0 or bitmap.rows == 0:
            return None
        gray = np.array(bitmap.buffer, dtype=np.float32).reshape(bitmap.rows, bitmap.pitch)
        return gray[:, : bitmap.width] / 255, slot.bitmap_left, slot.bitmap_top


def unshared(ours, theirs, shift):
    """The ink area that two glyphs do not share, `theirs` moved `shift` pixels to the right."""
    (a, ax, ay), (b, bx, by) = ours, theirs
    bx += shift
    left, top = min(ax, bx), max(ay, by)
    right = max(ax + a.shape[1], bx + b.shape[1])
    bottom = min(ay - a.shape[0], by - b.shape[0])
    canvas = np.zeros((top - bottom, right - left, 2), dtype=np.float32)
    canvas[top - ay : top - ay + a.shape[0], ax - left : ax - left + a.shape[1], 0] = a
    canvas[top - by : top - by + b.shape[0], bx - left : bx - left + b.shape[1], 1] = b
    return float(np.abs(canvas[..., 0] - canvas[..., 1]).sum())


def smallest(ours, theirs, shifts):
    """(shift, area) of the shift that leaves the least ink unshared, the smaller shift on a tie."""
    areas = {shift: unshared(ours, theirs, shift) for shift in shifts}
    best = min(areas, key=lambda shift: (areas[shift], abs(shift)))
    return best, areas[best]


class Pair:
    """An Office face and a draft face, each drawn at the coarse and the fine size."""

    def __init__(self, office, draft):
        self.office = [Face(office, ppem) for ppem in (COARSE, FINE)]
        self.draft = [Face(draft, ppem) for ppem in (COARSE, FINE)]

    def drawn(self, code):
        """(Office ink, draft ink, pixels per em) at the fine size, or at the coarse size for a glyph
        too large for FreeType's rasterizer at the fine size."""
        for index in (1, 0):
            try:
                return self.office[index].ink(code), self.draft[index].ink(code), self.office[index].ppem
            except freetype.FT_Exception:
                continue
        raise SystemExit(f"U+{code:04X} cannot be drawn")

    def area(self, code):
        """The share of the Office ink that the draft glyph leaves unshared at its own place."""
        ours, theirs, _ = self.drawn(code)
        return unshared(ours, theirs, 0) / float(ours[0].sum())

    def best_shift(self, code):
        """The draft glyph's best sideways move in em, and the share of the Office ink left
        unshared there, or None when either glyph has no ink."""
        ours, theirs = self.office[0].ink(code), self.draft[0].ink(code)
        if ours is None or theirs is None:
            return None
        reach = round(REACH * COARSE)
        coarse, _ = smallest(ours, theirs, range(-reach, reach + 1))
        ours, theirs, ppem = self.drawn(code)
        step = ppem // COARSE
        shift, area = smallest(ours, theirs, range(coarse * step - step + 1, coarse * step + step))
        return shift / ppem, area / float(ours[0].sum())


def shared_codes(*faces):
    codes = set.intersection(*(set(TTFont(face, lazy=True).getBestCmap()) for face in faces))
    return sorted(code for code in codes if script_of(code) != "Arab")


def measure(args):
    if len(args.faces) % 3:
        raise SystemExit("give the faces in threes: OFFICE BEFORE AFTER")
    for office, before, after in zip(args.faces[::3], args.faces[1::3], args.faces[2::3]):
        old, new = Pair(office, before), Pair(office, after)
        rows = []
        for code in shared_codes(office, before, after):
            found = new.best_shift(code)
            if found is None or old.draft[0].ink(code) is None:
                continue
            shift, best = found
            rows.append((code, script_of(code), old.area(code), new.area(code), best, -shift))
        report(after, rows, args.top, args.show)


def report(path, rows, top, show):
    print(os.path.basename(path))
    by_script = defaultdict(list)
    for row in rows:
        by_script[row[1]].append(row)
    order = sorted(by_script, key=lambda s: (s != "Latn", -len(by_script[s])))
    for script in order + ["all"]:
        group = rows if script == "all" else by_script[script]
        better = sum(1 for r in group if r[3] < r[2] - 0.01)
        worse = sum(1 for r in group if r[3] > r[2] + 0.01)
        far = sum(1 for r in group if abs(r[5]) > LIMIT)
        mean = lambda index: sum(r[index] for r in group) / len(group)  # noqa: E731
        print(f"  {script}: {len(group)} glyphs; mean unshared ink before {mean(2):.3f}, after {mean(3):.3f}, "
              f"at the best shift {mean(4):.3f}; after better {better}, worse {worse}; "
              f"after more than 0.01 em from the best shift {far}")
    print("  farthest from the best shift (em, + means the best shift lies to the left):")
    shown = [r for r in rows if chr(r[0]) in show]
    for row in sorted(rows, key=lambda r: -abs(r[5]))[:top] + [None] + shown:
        if row is None:
            print("  the characters of --show:")
            continue
        code, script, old, new, best, distance = row
        print(f"    U+{code:04X} {script} {distance:+.3f}  before {old:.3f} after {new:.3f} best {best:.3f}")


def moves(office, draft_path, names):
    """{glyph: move in units} of the glyphs of `names` ({glyph: character})."""
    pair = Pair(office, draft_path)
    upem = TTFont(draft_path, lazy=True)["head"].unitsPerEm
    found = {name: pair.best_shift(code) for name, code in names.items()}
    return {name: round(shift[0] * upem) for name, shift in found.items() if shift and round(shift[0] * upem)}


def apply(args):
    if len(args.faces) % 2:
        raise SystemExit("give the faces in pairs: OFFICE DRAFT")
    os.makedirs(args.out, exist_ok=True)
    for office, draft_path in zip(args.faces[::2], args.faces[1::2]):
        draft = TTFont(draft_path)
        cmap, glyf = draft.getBestCmap(), draft["glyf"]
        names = {}
        for code in shared_codes(office, draft_path):
            if not ARABIC_PART.match(cmap[code]):
                names.setdefault(cmap[code], code)
        out = os.path.join(args.out, os.path.basename(draft_path))
        moved = 0
        with tempfile.TemporaryDirectory() as work:
            current = draft_path
            for composite in (False, True):
                group = {name: code for name, code in names.items() if glyf[name].isComposite() == composite}
                for name, dx in moves(office, current, group).items():
                    shift_glyph(draft, name, dx)
                    moved += 1
                current = os.path.join(work, "step.ttf")
                draft.save(current)
                draft = TTFont(current)
                glyf = draft["glyf"]
        draft.save(out)
        left = moves(office, out, names)
        print(f"{os.path.basename(draft_path)}: {moved} moves; more than 2 units from the best shift now "
              f"{sum(1 for dx in left.values() if abs(dx) > 2)} of {len(names)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    measuring = commands.add_parser("measure")
    measuring.add_argument("faces", nargs="+")
    measuring.add_argument("--top", type=int, default=15)
    measuring.add_argument("--show", default="f1")
    applying = commands.add_parser("apply")
    applying.add_argument("out")
    applying.add_argument("faces", nargs="+")
    args = parser.parse_args()
    measure(args) if args.command == "measure" else apply(args)


if __name__ == "__main__":
    main()
