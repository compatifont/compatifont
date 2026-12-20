"""The test of the open fonts' build that no outline is stretched or scaled glyph by glyph: fails
when a glyph of a draft differs from its base's outline by more than a move across, outside a
named list of glyphs drawn new.

- Each glyph of DRAFT whose name BASE has (Arimo, Tinos or Carlito, the same style, the same
  units per em) must have the base glyph's contours, components decomposed, each point moved by
  one and the same x and not at all in y; a glyph without contours passes (an empty glyph has no
  shape to keep). With `--slant DEGREES`, for an italic face that the build slants from its
  upright base (`base_faces.py --slant`), the base glyph's contours are first slanted to the right
  by DEGREES, each point rounded, as that step slants them.
- Each glyph that OUTLINES (FACE.outlines.tsv of `arabic_observed.py`) lists must be NOTO's glyphs
  at their x and y, less the lift, in the draft's units (one scale for both sides, the units per
  em of the draft over Noto's), moved by the listed x, followed by exactly the listed joining
  strokes as rectangles, all moved up by the face's one rise that the list's first line gives,
  the same for every listed glyph; no other glyph may move up or down, save one: each glyph that
  HAMZA (FACE.hamza.tsv of `hamza_move.py`: name, contour indices, amount) lists must have exactly
  the listed contours, its hamza, moved up by the listed amount, which is more than 0, and must be
  a glyph of OUTLINES; and each glyph that MARKS (FACE.marks.tsv of `vowel_marks.py`: name, amount)
  lists, an Arabic vowel mark, must have its whole outline moved up or down by the listed amount
  and must be a glyph of OUTLINES.
- Each glyph that a BORROWED list (FACE.borrowed.tsv of `borrowed_glyphs.py`, or FACE.added.tsv
  of `added_glyphs.py` with the factor 1.0: name, character, font, the font's glyph, factor, move;
  `--borrowed` may be given more than once) lists must be the listed glyph of the font that a
  `--font NAME FILE FACTOR` option names, scaled on both axes by that one recorded FACTOR (the
  factor of every glyph from the font, never one of its own) times the draft's units per em over
  the font's, each point rounded (a font with `CFF ` outlines drawn as `borrowed_glyphs.py` draws
  it), and moved by one x, and for a line with a seventh field moved up by that amount: a math
  sign centered on the Office sign's ink (`borrowed_glyphs.py --center`). FILE may be FILE#N, the
  N-th face of a collection, and FACTOR `-` for a font without one factor, whose glyphs only an
  NARY list may name. A listed glyph without contours that no character maps to passes: a later
  step emptied it, as the Arabic step empties the Arabic that it replaced.
- Each glyph that an NARY list (FACE.nary.tsv of `math_table.py`: name, character, font, the
  font's glyph, factor, move across, move up) names must be the listed glyph of the `--font`
  font scaled on both axes by the listed factor, its own, times the draft's units per em over the
  font's, each point rounded, moved by one x and up by the listed amount: the glyph of an n-ary
  operator that a layout draws, as tall as the Office glyph. The line goes before a BORROWED line
  of the same glyph, which it redraws.
- Each other glyph whose name NOTO has (or has without a `.N` that the merge of Noto's Arabic
  added where the base had the name) must be Noto's glyph in the draft's units, moved by one x.
- Each glyph that a COPIES list (FACE.copies.tsv of `math_table.py`: name, the glyph that it
  draws, move) names must be that glyph of the draft, components decomposed, moved by one x.
- Each glyph that an ASSEMBLED list (FACE.assembled.tsv of `math_table.py`: name, then each
  part's glyph and offsets as GLYPH@X,Y) names must be exactly those glyphs of the draft at those
  offsets, end to end along its axis; each part is a borrowed glyph that its own line judges.
- Each glyph that a COMPOSED list (FACE.composed.tsv of `letter_parts.py`: name, character, then
  each part's glyph and the left edge of its points as GLYPH@X) names must be the base's glyphs of
  its parts, each moved across so that the left edge of its points is the listed X, all of them
  moved by one more x: a character drawn from the font's own letters.
- Each glyph that a FITTED list (FACE.fitted.tsv of `room_fit.py`: name, character, factor, move)
  names with a factor below 1 must be what its own line or the line of its list above gives,
  squeezed across first: each point's x moved toward the leftmost point's, to that factor of its
  distance, rounded. A factor of 1 is a move across only, which every judgement allows.
- Any other glyph with contours fails, unless DRAWN_NEW (a file of glyph names, one per line)
  names it.

Prints the counts and each failing glyph's name, and exits 1 when any glyph fails.

`uv run -q --with fonttools python3 -I -B outline_check.py DRAFT BASE [--slant DEGREES] [--noto
NOTO --outlines OUTLINES [--hamza HAMZA] [--marks MARKS]] [--borrowed BORROWED --font NAME FILE
FACTOR...] [--nary NARY...] [--copies COPIES...] [--assembled ASSEMBLED...] [--composed
COMPOSED...] [--fitted FITTED...] [--drawn-new DRAWN_NEW]`
"""

import argparse
import collections
import os
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from fontTools.pens.recordingPen import DecomposingRecordingPen, RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from barred_i import barred_i_contour, stem_geometry
from base_faces import slant
from borrowed_glyphs import scaled, units_per_em
from extrapolate import Extrapolation, extrapolate_font, read_advances
from face_file import open_face
from room_fit import squeezed
from rule_bars import bar_contour
from wdth_fit import replay_font

# A contour as its points (x, y, on curve), and a glyph as its contours.
Point = tuple[float, float, int]
Contours = list[list[Point]]
Transform = tuple[float, float, float, float, float, float]
IDENTITY: Transform = (1, 0, 0, 1, 0, 0)


def contours(font: TTFont, name: str, transform: Transform = IDENTITY) -> Contours:
    """The glyph `name` of `font`, components decomposed, as its contours."""
    glyph_set = font.getGlyphSet()
    recording = DecomposingRecordingPen(glyph_set)
    glyph_set[name].draw(recording)
    return of_recording(recording, transform)


def of_recording(recording: RecordingPen, transform: Transform) -> Contours:
    pen = TTGlyphPen(None)
    recording.replay(TransformPen(pen, transform))
    return of_glyph(pen.glyph())


def of_glyph(glyph: Any) -> Contours:  # noqa: ANN401 - a fontTools glyph
    """The contours of a simple glyph as points (x, y, on the curve), without the contours of one
    point, which draw no ink and which a glyph drawn through a pen loses, so that a glyph reads the
    same from the file and through a pen."""
    if glyph.numberOfContours <= 0:
        return []
    found, start = [], 0
    for end in glyph.endPtsOfContours:
        points = zip(glyph.coordinates[start : end + 1], glyph.flags[start : end + 1], strict=True)
        if end > start:
            found.append([(x, y, flag & 1) for (x, y), flag in points])
        start = end + 1
    return found


def drawn(font: TTFont, name: str) -> Contours:
    glyph: Any = font["glyf"][name]
    if glyph.isComposite():
        return contours(font, name)
    return of_glyph(glyph)


def moved_only(ours: Contours, theirs: Contours) -> bool:
    """Whether `ours` is `theirs` moved by one x and no y."""
    if len(ours) != len(theirs) or any(len(a) != len(b) for a, b in zip(ours, theirs, strict=True)):
        return False
    moves = {
        (a[0] - b[0], a[1] - b[1], a[2] - b[2])
        for c, d in zip(ours, theirs, strict=True)
        for a, b in zip(c, d, strict=True)
    }
    return len(moves) <= 1 and all(dy == 0 and flag == 0 for _, dy, flag in moves)


def rectangle(x0: int, x1: int, y0: int, y1: int) -> list[Point]:
    return [(x0, y0, 1), (x0, y1, 1), (x1, y1, 1), (x1, y0, 1)]


def noto_expected(noto: TTFont, entry: Sequence[str], scale: float, rise: int = 0) -> Contours:
    """The contours that an entry of the outlines list gives: Noto's glyphs, the move and strokes,
    all moved up by `rise`."""
    glyph_text, lift, move, strokes = entry
    order, glyph_set = noto.getGlyphOrder(), noto.getGlyphSet()
    recording = RecordingPen()
    for part in glyph_text.split(";"):
        glyph, x, y = (int(v) for v in part.split(":"))
        if glyph == 0:
            continue
        pen = DecomposingRecordingPen(glyph_set)
        glyph_set[order[glyph]].draw(pen)
        pen.replay(TransformPen(recording, (1, 0, 0, 1, x, y)))
    found = of_recording(recording, (scale, 0, 0, scale, int(move), -float(lift) * scale))
    for stroke in [] if strokes == "-" else strokes.split(";"):
        x0, x1, y0, y1 = (int(v) for v in stroke.split(":"))
        found.append(rectangle(x0, x1, y0, y1))
    return [[(x, y + rise, flag) for x, y, flag in contour] for contour in found]


def hamza_moved(found: Contours, indices: set[int], amount: int) -> Contours:
    """`found` with the contours `indices` moved up by `amount`."""
    return [
        [(x, y + amount, flag) for x, y, flag in contour] if index in indices else contour
        for index, contour in enumerate(found)
    ]


def rows(path: str | None) -> list[list[str]]:
    """The tab-separated lines of the file `path`, none without one."""
    if path is None:
        return []
    with open(path) as file:
        return [line.rstrip("\n").split("\t") for line in file]


@dataclass
class Lists:
    """What the build's lists say of the draft's glyphs."""

    listed: dict[str, list[str]] = field(default_factory=dict)
    rise: int = 0
    hamza: dict[str, tuple[set[int], int]] = field(default_factory=dict)
    marks: dict[str, int] = field(default_factory=dict)
    borrowed: dict[str, tuple[str, str, str, int]] = field(default_factory=dict)
    nary: dict[str, tuple[str, str, str, int]] = field(default_factory=dict)
    copies: dict[str, str] = field(default_factory=dict)
    assembled: dict[str, list[tuple[str, int, int]]] = field(default_factory=dict)
    composed: dict[str, list[tuple[str, int]]] = field(default_factory=dict)
    fitted: dict[str, float] = field(default_factory=dict)
    bars: dict[str, tuple[int, int, int, int, int]] = field(default_factory=dict)
    barred_i: dict[str, tuple[int, int, int, dict[int, int]]] = field(default_factory=dict)
    new: set[str] = field(default_factory=set)


def cells(row: Sequence[str]) -> list[tuple[str, int, int]]:
    """The parts of an assembled glyph's row: each GLYPH@X,Y as (glyph, x, y)."""
    found = []
    for cell in row:
        glyph, _, offsets = cell.rpartition("@")
        x, _, y = offsets.partition(",")
        found.append((glyph, int(x), int(y)))
    return found


def placed(row: Sequence[str]) -> list[tuple[str, int]]:
    """The parts of a composed glyph's row: each GLYPH@X as (glyph, x)."""
    return [(cell.rpartition("@")[0], int(cell.rpartition("@")[2])) for cell in row]


def _parse_barred_i(paths: Sequence[str]) -> dict[str, tuple[int, int, int, dict[int, int]]]:
    found: dict[str, tuple[int, int, int, dict[int, int]]] = {}
    for name, _, stem_idx, bar_w, bar_h, moves_str in (row for path in paths for row in rows(path)):
        moves = (
            {}
            if moves_str == "-"
            else {int(k): int(v) for item in moves_str.split(",") for k, v in [item.split(":")]}
        )
        found[name] = (int(stem_idx), int(bar_w), int(bar_h), moves)
    return found


def lists_of(arguments: argparse.Namespace) -> Lists:
    found = Lists()
    for name, *entry in rows(arguments.outlines):
        if name == "#rise":
            found.rise = int(entry[0])
        else:
            found.listed[name] = entry
    for name, indices, amount, *_ in rows(arguments.hamza):
        found.hamza[name] = ({int(index) for index in indices.split(",")}, int(amount))
    for name, amount, *_ in rows(arguments.marks):
        found.marks[name] = int(amount)
    for name, _, font, glyph, factor, _, *rise in (
        row for path in arguments.borrowed for row in rows(path)
    ):
        found.borrowed[name] = (font, glyph, factor, int(rise[0]) if rise else 0)
    for name, _, font, glyph, factor, _, rise in (
        row for path in arguments.nary for row in rows(path)
    ):
        found.nary[name] = (font, glyph, factor, int(rise))
    found.copies = {row[0]: row[1] for path in arguments.copies for row in rows(path)}
    found.assembled = {row[0]: cells(row[1:]) for path in arguments.assembled for row in rows(path)}
    found.composed = {row[0]: placed(row[2:]) for path in arguments.composed for row in rows(path)}
    found.fitted = {row[0]: float(row[2]) for path in arguments.fitted for row in rows(path)}
    for name, _, x0, y0, x1, y1, dx in (row for path in arguments.bars for row in rows(path)):
        found.bars[name] = (int(x0), int(y0), int(x1), int(y1), int(dx))
    found.barred_i = _parse_barred_i(arguments.barred_i)
    found.new = {row[0].strip() for row in rows(arguments.drawn_new)}
    return found


class Check:
    """The judgement of each glyph of a draft."""

    def __init__(
        self,
        draft: TTFont,
        base: TTFont,
        noto: TTFont | None,
        lists: Lists,
        fonts: dict[str, tuple[TTFont, str]],
        degrees: float = 0,
    ) -> None:
        self.draft, self.base, self.noto, self.lists, self.fonts = draft, base, noto, lists, fonts
        self.slant = slant(degrees) if degrees else IDENTITY
        self.scale = units_per_em(draft) / units_per_em(noto) if noto else 1
        self.base_names = set(base.getGlyphOrder())
        self.noto_names = set(noto.getGlyphOrder()) if noto else set()
        self.mapped = set((draft.getBestCmap() or {}).values())

    def noto_name(self, name: str) -> str:
        """Noto's name of a glyph that the merge of Noto's Arabic into the draft renamed: `.N`
        added where the base had the name already."""
        stem, _, number = name.rpartition(".")
        known = stem in self.noto_names and stem in self.base_names
        return stem if number.isdigit() and known else name

    def expected(self, name: str) -> Contours | None:
        if self.noto is None:
            return None
        return noto_expected(self.noto, self.lists.listed[name], self.scale, self.lists.rise)

    def from_noto(self, name: str, ours: Contours) -> tuple[str, bool]:
        """The judgement of a glyph that the outlines list names."""
        expected = self.expected(name)
        if name in self.lists.hamza:
            indices, amount = self.lists.hamza[name]
            ok = expected is not None and amount > 0
            return "from Noto, hamza moved up", ok and ours == hamza_moved(
                expected, indices, amount
            )
        if name in self.lists.marks:
            amount = self.lists.marks[name]
            ok = expected is not None and amount != 0
            whole = set(range(len(expected or [])))
            return "from Noto, vowel mark moved", ok and ours == hamza_moved(
                expected or [], whole, amount
            )
        return "from Noto", expected is not None and ours == expected

    def borrowed(self, name: str, ours: Contours) -> tuple[str, bool]:
        """The judgement of a glyph that the list of borrowed glyphs names."""
        font_name, glyph, factor, rise = self.lists.borrowed[name]
        if font_name not in self.fonts:
            return "borrowed from a font without --font", False
        font, recorded = self.fonts[font_name]
        if recorded == "-":
            return "borrowed from a font without one factor", False
        scale = float(recorded) * units_per_em(self.draft) / units_per_em(font)
        expected = [
            [(x, y + rise, flag) for x, y, flag in contour]
            for contour in of_glyph(scaled(font, glyph, scale))
        ]
        kind = f"borrowed from {font_name}{', moved up or down' if rise else ''}"
        return kind, factor == recorded and moved_only(ours, self.fitted(name, expected))

    def fitted(self, name: str, expected: Contours) -> Contours:
        """`expected` squeezed across by the factor that the fitted list gives `name`, if any."""
        factor = self.lists.fitted.get(name, 1.0)
        if factor == 1:
            return expected
        points = squeezed([(x, y) for contour in expected for x, y, _ in contour], factor)
        found, start = [], 0
        for contour in expected:
            moved = points[start : start + len(contour)]
            found.append([(x, y, p[2]) for (x, y), p in zip(moved, contour, strict=True)])
            start += len(contour)
        return found

    def composed(self, name: str, ours: Contours) -> tuple[str, bool]:
        """The judgement of a glyph that the list of composed glyphs names."""
        expected: Contours = []
        for glyph, x in self.lists.composed[name]:
            base_glyph = self.base_name(glyph)
            if base_glyph not in self.base_names:
                return "composed of the base's letters", False
            part = contours(self.base, base_glyph, self.slant)
            left = min((point[0] for contour in part for point in contour), default=0)
            expected += [[(px + x - left, py, flag) for px, py, flag in c] for c in part]
        return "composed of the base's letters", moved_only(ours, self.fitted(name, expected))

    def nary(self, name: str, ours: Contours) -> tuple[str, bool]:
        """The judgement of a glyph that the list of n-ary glyphs names."""
        font_name, glyph, factor, rise = self.lists.nary[name]
        if font_name not in self.fonts:
            return "an n-ary glyph from a font without --font", False
        font = self.fonts[font_name][0]
        scale = float(factor) * units_per_em(self.draft) / units_per_em(font)
        expected = [
            [(x, y + rise, flag) for x, y, flag in contour]
            for contour in of_glyph(scaled(font, glyph, scale))
        ]
        return f"an n-ary glyph from {font_name}", moved_only(ours, expected)

    def judge(self, name: str) -> tuple[str, bool]:
        ours = drawn(self.draft, name)
        if name in self.lists.listed:
            return self.from_noto(name, ours)
        if name in self.lists.hamza or name in self.lists.marks:
            return "moved outside OUTLINES, or both a hamza and a vowel mark", False
        if name in self.lists.nary:
            return self.nary(name, ours)
        if name in self.lists.bars:
            x0, y0, x1, y1, dx = self.lists.bars[name]
            expected: Contours = [
                [(float(x), float(y), flag) for x, y, flag in bar_contour(x0, y0, x1, y1, dx)]
            ]
            return "pure geometric bar", moved_only(ours, expected)
        if name in self.lists.borrowed:
            if not ours and name not in self.mapped:
                return "borrowed, then emptied", True
            return self.borrowed(name, ours)
        return self.derived(name, ours)

    def derived(self, name: str, ours: Contours) -> tuple[str, bool]:
        if name in self.lists.barred_i:
            return self.check_barred_i(name, ours)
        if name in self.lists.composed:
            return self.composed(name, ours)
        if name in self.lists.copies:
            source = self.lists.copies[name]
            return "a copy of a glyph", moved_only(ours, drawn(self.draft, source))
        if name in self.lists.assembled:
            parts = self.lists.assembled[name]
            expected = [
                contour
                for glyph, x, y in parts
                for contour in contours(self.draft, glyph, (1, 0, 0, 1, x, y))
            ]
            listed = all(glyph in self.lists.borrowed for glyph, _, _ in parts)
            return "assembled from borrowed parts", listed and ours == expected
        return self.other(name, ours)

    def base_name(self, name: str) -> str:
        """Base's name of a glyph that `open_draft.set_advances` split when two Office characters
        gave one base glyph different advances: `.uXXXX` added to the base glyph's name."""
        if name in self.base_names:
            return name
        stem, _, suffix = name.rpartition(".")
        if stem in self.base_names and suffix.startswith("u") and len(suffix) >= 5:
            try:
                int(suffix[1:], 16)
            except ValueError:
                return name
            return stem
        return name

    def check_barred_i(self, name: str, ours: Contours) -> tuple[str, bool]:
        """Replays barred capital-I transformation on the base glyph's contours and verifies."""
        base_glyph = self.base_name(name)
        if base_glyph not in self.base_names:
            return "barred capital I", False
        stem_idx, bar_w, bar_h, moves = self.lists.barred_i[name]
        base_contours = contours(self.base, base_glyph, self.slant)
        if stem_idx >= len(base_contours):
            return "barred capital I", False
        stem_pts = [(round(x), round(y), flag) for x, y, flag in base_contours[stem_idx]]
        geom = stem_geometry(stem_pts)
        if geom is None:
            return "barred capital I", False
        x_bl, x_br, y0, y1, slant_run = geom
        expected: Contours = []
        for idx, contour in enumerate(base_contours):
            if idx == stem_idx:
                pts = barred_i_contour(x_bl, x_br, y0, y1, slant_run, bar_w, bar_h)
                expected.append([(float(x), float(y), flag) for x, y, flag in pts])
            else:
                dx = moves.get(idx, 0)
                expected.append([(x + dx, y, flag) for x, y, flag in contour])
        return "barred capital I", moved_only(ours, expected)

    def other(self, name: str, ours: Contours) -> tuple[str, bool]:
        if not ours:
            return "empty", True
        base_glyph = self.base_name(name)
        if base_glyph in self.base_names:
            return "from the base", moved_only(ours, contours(self.base, base_glyph, self.slant))
        if self.noto is not None and self.noto_name(name) in self.noto_names:
            noto = contours(self.noto, self.noto_name(name), (self.scale, 0, 0, self.scale, 0, 0))
            return "Noto's by name", moved_only(ours, noto)
        return "drawn new", name in self.lists.new


def parsed(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="outline_check.py")
    parser.add_argument("draft")
    parser.add_argument("base")
    parser.add_argument("--slant", type=float, default=0, metavar="DEGREES")
    parser.add_argument("--extrapolate", metavar="AXIS:START:END:TX:TY:SX:SY")
    parser.add_argument("--advances", metavar="OFFICE_FACE")
    for flag in ("--noto", "--outlines", "--hamza", "--marks", "--drawn-new"):
        parser.add_argument(flag)
    parser.add_argument("--borrowed", action="append", default=[])
    parser.add_argument("--nary", action="append", default=[])
    parser.add_argument("--copies", action="append", default=[])
    parser.add_argument("--assembled", action="append", default=[])
    parser.add_argument("--composed", action="append", default=[])
    parser.add_argument("--fitted", action="append", default=[])
    parser.add_argument("--bars", action="append", default=[])
    parser.add_argument("--barred-i", action="append", default=[])
    parser.add_argument(
        "--font", nargs=3, action="append", default=[], metavar=("NAME", "FILE", "FACTOR")
    )
    parser.add_argument("--wdth-fit", nargs=2, action="append", default=[], metavar=("NAME", "TSV"))
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None, write: Callable[[str], None] = print) -> None:
    arguments = parsed(argv)
    draft, base = TTFont(arguments.draft), TTFont(arguments.base)
    if arguments.extrapolate:
        advs = read_advances(arguments.advances) if arguments.advances else None
        base, _ = extrapolate_font(base, Extrapolation.parse(arguments.extrapolate), advs)
    if units_per_em(draft) != units_per_em(base):
        raise SystemExit("the draft and its base have other units per em")
    noto = TTFont(arguments.noto) if arguments.noto else None
    wdth_fits = dict(arguments.wdth_fit)
    fonts = {
        name: (
            replay_font(path, wdth_fits[name]) if name in wdth_fits else open_face(path),
            factor,
        )
        for name, path, factor in arguments.font
    }
    lists = lists_of(arguments)
    check = Check(draft, base, noto, lists, fonts, arguments.slant)
    counts: collections.Counter[tuple[str, bool]] = collections.Counter()
    failing = []
    for name in draft.getGlyphOrder():
        kind, ok = check.judge(name)
        counts[(kind, ok)] += 1
        if not ok:
            failing.append(name)
    summary = {
        f"{kind} {'passes' if ok else 'fails'}": count
        for (kind, ok), count in sorted(counts.items())
    }
    write(f"{summary} Arabic rise {lists.rise}")
    for name in failing:
        write(f"fails: {name}")
    sys.exit(1 if failing else 0)


if __name__ == "__main__":
    main()
