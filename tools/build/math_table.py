"""math_table.py OUT OFFICE FACE --font NAME FILE FACTOR [--nary NAME FILE... --weight W
--operators U+XXXX,... [--radicals U+XXXX,...]]: the `MATH` table of an open face in the
place of a math font, such as Caladea Math CF in the place of Cambria Math, with the glyphs that
the table needs. The table holds the Office face OFFICE's numbers as dimensions, never one of its
outlines:

- its constants, and for each glyph of FACE whose Office glyph has them, the italic correction,
  the top accent place, the math kerns and whether it is an extended shape;
- for each glyph that the Office table makes taller or wider and the borrowed font FILE (NAME, at
  its one factor FACTOR) makes so too, the variants and the assembly of parts, with the Office
  sizes, connector lengths and overlap. The borrowed font's variants other than its base glyph go
  to the Office variants that FACE lacks, each at most once, by the size of their ink along the
  growing axis at FACTOR (times FACE's units per em over the font's): each to a variant whose
  size is within NEAR of its own, as many as can be, of those as many as can be also within WIDE
  across, and then those nearest along and across. A
  variant that gets none is the borrowed font's parts assembled to the Office variant's size, a
  glyph of their glyphs placed end to end with even overlaps of at least the font's own, where
  the parts' shortest assembly is at most NEAR longer; else it is the borrowed variant nearest its
  size, and a gap. A part is the borrowed part in the same place:
  the first, the last, an extender or one between. Each has the Office glyph's advance, its ink
  centered across on the Office glyph's ink, and an assembled variant along the axis too.
- for each n-ary operator of `--operators`, the two glyphs that a layout draws of it: its own
  glyph, in a line, and the display variant (the first Office variant at least
  `DisplayOperatorMinHeight` tall), in a display. Each is a glyph of the operator, its own or a
  variant, of one of the `--nary` fonts, scaled by one factor of its own (written with six
  decimals) so that the box of its points is as tall as the Office glyph's to one unit, and moved
  so that its box sits on the Office glyph's box, its bottom on the Office bottom and its middle
  across on the Office middle. Of the glyphs within WIDE across, it is the one whose stroke (twice
  its area over the length of its outline, after the factor) is nearest the Office glyph's, of
  the first `--nary` font, in their order, with one within W of it; where no font has one within
  W, the nearest of all, and a gap. The operator's own glyph is redrawn in place. The same holds
  for each radical of `--radicals`, for its own glyph and every vertical variant that is not
  assembled from parts.

With the table comes a new `GSUB` of the Office face's script forms (`ssty`), flattened accents
(`flac`) and dotless forms (`dtls`), in the Office face's scripts: a form that FACE lacks is a
glyph of one component, FACE's glyph of the form's source moved sideways by the Office form's
change of left side, at the Office form's advance, and a dotless form that FACE lacks is the
borrowed font's dotless form of the same character, as a variant is.

OUT gets the face, FACE.math.tsv (each borrowed glyph, in the list format of
`borrowed_glyphs.py`: name, -, font, the font's glyph, factor, move), FACE.nary.tsv (each n-ary
glyph: name, character, font, the font's glyph, its factor, move across, move up),
FACE.copies.tsv (each copied form: name, the glyph that it draws, move), FACE.assembled.tsv (each
assembled variant:
name, then each part's glyph and offsets as GLYPH@X,Y) and FACE.math-gaps.tsv (what of the
Office table and forms the face does not get, and why).

FILE may be FILE#N, the N-th face of a collection.

`uv run python3 -I -B tools/build/math_table.py OUT OFFICE FACE --font NAME FILE FACTOR [--nary
NAME FILE... --weight W --operators U+XXXX,... [--radicals U+XXXX,...]]`
"""

import argparse
import collections
import copy
import itertools
import os
import sys
from collections.abc import Callable, Iterable, Mapping, Sequence
from math import log
from typing import Any

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.perimeterPen import PerimeterPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import otTables

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from borrowed_glyphs import Borrowed, scaled, units_per_em
from face_file import open_face

FEATURES = ("ssty", "flac", "dtls")
AXES = ("Vert", "Horiz")
EXTENDER = 1
# The largest share by which a borrowed variant's size may differ from the Office variant's that
# it stands in for.
NEAR = 0.15
# The largest share by which a borrowed variant's ink across the axis should differ from the Office
# variant's: of the matchings with the most variants within NEAR, the build takes one with the
# most also within WIDE across (the limits of `math_ink.py` for Caladea Math CF).
WIDE = 0.25
Box = tuple[float, float, float, float]
# A slot as its number, its size along the axis and its Office ink's length across; an option as
# its glyph and its ink's lengths along and across.
Slot = tuple[int, float, float]
Option = tuple[str, float, float]
# A glyph that may draw an n-ary operator: its font's place in the order, how far its stroke is
# from the Office glyph's (as a logarithm and as a share), the font, the font's glyph, the factor
# and the glyph scaled by it.
Candidate = tuple[int, float, float, Borrowed, str, str, Any]


def off(their: float, size: float) -> float:
    """The share by which `their` differs from `size`, 0 without a size."""
    return abs(their - size) / size if size else 0.0


def matching(slots: Sequence[Slot], options: Sequence[Option]) -> dict[int, str]:
    """Each slot with the option that stands in for it: each option at most once and in the order
    of sizes, as many slots as can be with an option within NEAR along the axis, of those as many
    as can be also within WIDE across, and of those the least sum of shares off along and across."""
    ordered = sorted(options, key=lambda option: option[1])
    empty: tuple[int, int, float, tuple[tuple[int, str], ...]] = (0, 0, 0.0, ())
    best = [[empty] * (len(ordered) + 1) for _ in range(len(slots) + 1)]

    def rank(item: tuple[int, int, float, tuple[tuple[int, str], ...]]) -> tuple[int, int, float]:
        return item[0], item[1], -item[2]

    for i, (number, size, side) in enumerate(slots, 1):
        for j, (glyph, their, their_side) in enumerate(ordered, 1):
            found = max(best[i - 1][j], best[i][j - 1], key=rank)
            if off(their, size) <= NEAR:
                count, wide, cost, pairs = best[i - 1][j - 1]
                pick = (
                    count + 1,
                    wide + (off(their_side, side) <= WIDE),
                    cost + off(their, size) + off(their_side, side),
                    (*pairs, (number, glyph)),
                )
                found = max(found, pick, key=rank)
            best[i][j] = found
    return dict(best[len(slots)][len(ordered)][3])


def across(axis: str) -> str:
    """The other axis."""
    return "Horiz" if axis == "Vert" else "Vert"


def extent(box: Box | None, axis: str) -> float:
    """The length of the ink box `box` along `axis`: its height for Vert, its width for Horiz."""
    if box is None:
        return 0.0
    return box[3] - box[1] if axis == "Vert" else box[2] - box[0]


def lengths(parts: Sequence[Any], scale: float) -> tuple[list[float], list[float]]:
    """The scaled full advances of `parts` and the largest overlap of each joint between them."""
    full = [part.FullAdvance * scale for part in parts]
    joints = [
        min(first.EndConnectorLength, then.StartConnectorLength) * scale
        for first, then in itertools.pairwise(parts)
    ]
    return full, joints


def laid(
    parts: Sequence[Any], size: float, overlap: float, scale: float
) -> list[tuple[Any, float]]:
    """The parts of an assembly with extenders repeated as few times as reach `size`, each with
    its offset along the axis, the joints overlapping evenly by at least `overlap`."""
    sequence: list[Any] = []
    for repeats in range(64):
        sequence = [
            part for part in parts for _ in range(repeats if part.PartFlags & EXTENDER else 1)
        ]
        full, joints = lengths(sequence, scale)
        if sum(full) - len(joints) * overlap >= size or not any(
            part.PartFlags & EXTENDER for part in parts
        ):
            break
    full, joints = lengths(sequence, scale)
    even = (sum(full) - size) / len(joints) if joints else 0.0
    offsets, at = [], 0.0
    for index, part in enumerate(sequence):
        offsets.append((part, at))
        if index < len(joints):
            at += full[index] - min(max(even, overlap), joints[index])
    return offsets


def shortest(parts: Sequence[Any], overlap: float, scale: float) -> float:
    """The length of the shortest assembly of `parts`: without extenders, at the largest
    overlaps."""
    placed = laid(parts, 0.0, overlap, scale)
    if not placed:
        return 0.0
    part, at = placed[-1]
    return at + part.FullAdvance * scale


def ink(glyph_set: Any, name: str) -> Box | None:  # noqa: ANN401 - a fontTools glyph set
    """The ink box of the glyph `name` (left, bottom, right, top), or None for no ink."""
    pen = BoundsPen(glyph_set)
    glyph_set[name].draw(pen)
    return pen.bounds


def value(number: int) -> Any:  # noqa: ANN401 - fontTools makes these classes at run time
    """A math value record of `number`, without a device table."""
    record: Any = otTables.MathValueRecord()
    record.Value, record.DeviceTable = number, None
    return record


def coverage(glyphs: Iterable[str]) -> Any:  # noqa: ANN401 - a fontTools table
    found: Any = otTables.Coverage()
    found.glyphs = list(glyphs)
    return found


def plain(table: Any) -> Any:  # noqa: ANN401 - a fontTools table
    """A copy of `table` without its device tables, which the build does not take."""
    found = copy.deepcopy(table)
    stack = [found]
    while stack:
        item = stack.pop()
        if isinstance(item, list):
            stack.extend(item)
        elif hasattr(item, "__dict__"):
            if hasattr(item, "DeviceTable"):
                item.DeviceTable = None
            stack.extend(item.__dict__.values())
    return found


def forms_of(font: TTFont, tag: str) -> dict[str, list[str]]:
    """The forms that the feature `tag` of `font` gives each glyph, in its lookups' order."""
    gsub: Any = font["GSUB"].table if "GSUB" in font else None
    if gsub is None:
        return {}
    indices = sorted(
        {
            index
            for record in gsub.FeatureList.FeatureRecord
            if record.FeatureTag == tag
            for index in record.Feature.LookupListIndex
        }
    )
    found: dict[str, list[str]] = {}
    for index in indices:
        lookup = gsub.LookupList.Lookup[index]
        for table in lookup.SubTable:
            for source, targets in substitutions(
                table.ExtSubTable if lookup.LookupType == 7 else table
            ):
                found.setdefault(source, targets)
    return found


def substitutions(table: Any) -> list[tuple[str, list[str]]]:  # noqa: ANN401 - a fontTools table
    """The glyphs that one single or alternate substitution gives each glyph."""
    if hasattr(table, "alternates"):
        return [(source, list(targets)) for source, targets in table.alternates.items()]
    if hasattr(table, "mapping"):
        return [(source, [target]) for source, target in table.mapping.items()]
    return []


def office_scripts(office: TTFont) -> list[str]:
    """The Office face's scripts that have one of FEATURES, the default script first."""
    gsub: Any = office["GSUB"].table if "GSUB" in office else None
    if gsub is None:
        return []
    tags = {record.FeatureTag for record in gsub.FeatureList.FeatureRecord}
    found = [record.ScriptTag for record in gsub.ScriptList.ScriptRecord]
    return sorted(set(found), key=lambda tag: (tag != "DFLT", tag)) if tags & set(FEATURES) else []


def matched(parts: Sequence[Any], index: int, theirs: Sequence[Any]) -> Any:  # noqa: ANN401
    """The borrowed part in the place of the Office part `index`: an extender for an extender, the
    first for the first, the last for the last, and one between for one between; or None."""
    if not theirs:
        return None
    extenders = [part for part in theirs if part.PartFlags & EXTENDER]
    if parts[index].PartFlags & EXTENDER:
        return extenders[0] if extenders else None
    if index in (0, len(parts) - 1):
        return theirs[0] if index == 0 else theirs[-1]
    between = [part for part in theirs[1:-1] if not part.PartFlags & EXTENDER]
    return between[len(between) // 2] if between else next(iter(extenders), None)


def stroke(draw: Callable[[Any], None], glyph_set: Any = None) -> float:  # noqa: ANN401
    """The mean width of the strokes that `draw` draws: twice the area of the ink over the length
    of the outline, in the units that it draws in."""
    area, perimeter = AreaPen(glyph_set), PerimeterPen(glyph_set)
    draw(area)
    draw(perimeter)
    return 2 * abs(area.value) / perimeter.value if perimeter.value else 0.0


def ratio_across(box: Box, height: float, width: float) -> float:
    """The width of `box` scaled to `height` tall, over `width`."""
    return extent(box, "Horiz") / extent(box, "Vert") * height / width if box[3] > box[1] else 0.0


def their_variants(font: TTFont, name: str) -> list[str]:
    """The vertical variants of the glyph `name` in the `MATH` table of `font`, but the glyph."""
    variants = font["MATH"].table.MathVariants if "MATH" in font else None
    coverage = getattr(variants, "VertGlyphCoverage", None)
    if coverage is None or name not in coverage.glyphs:
        return []
    construction = variants.VertGlyphConstruction[coverage.glyphs.index(name)]
    return [r.VariantGlyph for r in construction.MathGlyphVariantRecord if r.VariantGlyph != name]


class Math:
    """The face's `MATH` table and its glyphs, made from the Office face and the borrowed font."""

    def __init__(
        self,
        face: TTFont,
        office: TTFont,
        borrowed: Borrowed,
        factor: str,
        nary: tuple[Sequence[Borrowed], float, frozenset[int]] = ((), 0.0, frozenset()),
        radicals: frozenset[int] = frozenset(),
    ) -> None:
        self.face, self.office, self.borrowed, self.factor = face, office, borrowed, factor
        self.nary, self.weight, self.operators = nary
        self.radicals = radicals
        self.least = office["MATH"].table.MathConstants.DisplayOperatorMinHeight
        self.scale = borrowed.factor * units_per_em(face) / units_per_em(borrowed.font)
        self.order = list(face.getGlyphOrder())
        self.office_set, self.their_set = office.getGlyphSet(), borrowed.font.getGlyphSet()
        office_cmap = office.getBestCmap() or {}
        self.encoded: dict[str, list[str]] = {}
        for code, name in sorted((face.getBestCmap() or {}).items()):
            other = office_cmap.get(code)
            if other is not None and name not in self.encoded.get(other, []):
                self.encoded.setdefault(other, []).append(name)
        self.code = {name: code for code, name in sorted(office_cmap.items(), reverse=True)}
        self.made: dict[str, str] = {}
        self.their_forms = forms_of(borrowed.font, "dtls")
        self.listed: list[str] = []
        self.copies: list[str] = []
        self.assembled: list[str] = []
        self.parts: dict[str, str] = {}
        self.gaps: list[str] = []
        self.nary_lines: list[str] = []
        self.redrawn: set[str] = set()

    def ours(self, office: str) -> list[str]:
        """FACE's glyphs for the Office glyph `office`: those of its characters, or the one made."""
        return self.encoded.get(office) or ([self.made[office]] if office in self.made else [])

    def add(self, hint: str, glyph: Any, office: str | None, advance: int = 0) -> str:  # noqa: ANN401
        """Adds `glyph` to FACE at the Office glyph's advance (or `advance` without one) under a
        new name like `hint`."""
        name, number = hint, 1
        while name in self.face["glyf"].glyphs:
            number += 1
            name = f"{hint}.{number}"
        glyf: Any = self.face["glyf"]
        glyf.glyphs[name] = glyph
        self.order.append(name)
        glyph.recalcBounds(glyf)
        side = glyph.xMin if glyph.numberOfContours else 0
        if office is not None:
            advance = self.office["hmtx"].metrics[office][0]
            self.made[office] = name
        self.face["hmtx"].metrics[name] = (advance, side)
        return name

    def take(self, office: str, their: str, hint: str) -> str:
        """The borrowed glyph `their` for the Office glyph `office`, centered on its ink."""
        if office in self.made:
            return self.made[office]
        font, factor = self.borrowed, self.factor
        glyph = scaled(font.font, their, self.scale_of(font))
        glyph.recalcBounds(self.face["glyf"])
        box, move = ink(self.office_set, office), 0
        if glyph.numberOfContours > 0 and box is not None:
            move = round((box[0] + box[2]) / 2 - (glyph.xMin + glyph.xMax) / 2)
            glyph.coordinates.translate((move, 0))
        name = self.add(hint, glyph, office)
        self.listed.append(f"{name}\t-\t{font.name}\t{their}\t{factor}\t{move}")
        return name

    def scale_of(self, font: Borrowed) -> float:
        """The scale of a glyph of `font` in FACE: its factor times FACE's units per em over its."""
        return font.factor * units_per_em(self.face) / units_per_em(font.font)

    def display_slot(self, office: str, records: Sequence[Any]) -> int | None:
        """The number of the variant that a display draws of the n-ary operator `office` of
        `--operators`, the first at least `DisplayOperatorMinHeight` tall; None for another
        glyph."""
        if self.code.get(office) not in self.operators:
            return None
        return next(
            (n for n, record in enumerate(records) if record.AdvanceMeasurement >= self.least),
            None,
        )

    def fitted(self, font: Borrowed, their: str, height: int) -> tuple[str, Any] | None:
        """The glyph `their` of `font` scaled by one factor of its own, written with six decimals,
        so that the box of its points is `height` tall, to one unit when no factor gives it
        exactly; and that factor. None for a glyph without ink."""
        glyf = self.face["glyf"]
        unit = scaled(font.font, their, units_per_em(self.face) / units_per_em(font.font))
        if unit.numberOfContours <= 0:
            return None
        unit.recalcBounds(glyf)
        if unit.yMax <= unit.yMin:
            return None
        factor, best = height / (unit.yMax - unit.yMin), None
        for _ in range(6):
            text = f"{factor:.6f}"
            glyph = scaled(
                font.font, their, float(text) * units_per_em(self.face) / units_per_em(font.font)
            )
            glyph.recalcBounds(glyf)
            got = glyph.yMax - glyph.yMin
            if best is None or abs(got - height) < abs(best[2] - height):
                best = (text, glyph, got)
            if got == height:
                break
            factor *= height / got
        return (best[0], best[1]) if best is not None else None

    def candidates(self, code: int, office: str, target: Any) -> list[Candidate]:  # noqa: ANN401
        """Each glyph of the operator `code` of each `--nary` font, scaled to the height of the
        Office glyph `office`, whose glyph `target` has its point box, and within WIDE across."""
        height, width = target.yMax - target.yMin, target.xMax - target.xMin
        weight = stroke(self.office_set[office].draw, self.office_set)
        found = []
        for order, font in enumerate(self.nary):
            name = (font.font.getBestCmap() or {}).get(code)
            for their in [name, *their_variants(font.font, name)] if name else []:
                box = ink(font.font.getGlyphSet(), their)
                # A glyph far outside WIDE across at the height is left out before it is scaled.
                if box is None or abs(ratio_across(box, height, width) - 1) > 2 * WIDE:
                    continue
                fit = self.fitted(font, their, height)
                if fit is None or abs((fit[1].xMax - fit[1].xMin) / width - 1) > WIDE:
                    continue
                glyph = fit[1]
                share = stroke(lambda pen, g=glyph: g.draw(pen, self.face["glyf"])) / weight
                found.append((order, abs(log(share)), share, font, their, fit[0], glyph))
        return found

    def weighed(self, code: int, office: str, ours: str | None, hint: str) -> str | None:
        """The n-ary glyph of the operator `code` for the Office glyph `office`: FACE's glyph
        `ours` redrawn in place, or a new glyph like `hint`; None when no `--nary` font has a
        glyph of the operator within WIDE across."""
        glyf: Any = self.office["glyf"]
        target = glyf[office]
        target.recalcBounds(glyf)
        found = self.candidates(code, office, target)
        if not found:
            self.gaps.append(f"U+{code:04X}\tno n-ary glyph within the limit across for {office}")
            return None
        within = [item for item in found if abs(item[2] - 1) <= self.weight]
        if within:
            pick = min(within, key=lambda item: item[:2])
        else:
            pick = min(found, key=lambda item: item[1])
            self.gaps.append(f"U+{code:04X}\tthe n-ary glyph for {office} beyond the stroke limit")
        _, _, _, font, their, factor, glyph = pick
        move = round((target.xMin + target.xMax) / 2 - (glyph.xMin + glyph.xMax) / 2)
        rise = target.yMin - glyph.yMin
        glyph.coordinates.translate((move, rise))
        name = self.add(hint, glyph, office) if ours is None else self.redraw(ours, glyph)
        self.nary_lines.append(
            f"{name}\tU+{code:04X}\t{font.name}\t{their}\t{factor}\t{move}\t{rise}"
        )
        return name

    def redraw(self, name: str, glyph: Any) -> str:  # noqa: ANN401 - a fontTools glyph
        """FACE's glyph `name` drawn as `glyph`, at its advance."""
        self.face["glyf"].glyphs[name] = glyph
        glyph.recalcBounds(self.face["glyf"])
        advance = self.face["hmtx"].metrics[name][0]
        self.face["hmtx"].metrics[name] = (advance, glyph.xMin)
        return name

    def copied(self, office: str, source: str, ours: str, hint: str) -> str:
        """The form `office` of the Office glyph `source` as FACE's glyph `ours`, moved."""
        if office in self.made:
            return self.made[office]
        metrics = self.office["hmtx"].metrics
        move = metrics[office][1] - metrics[source][1]
        pen = TTGlyphPen(self.face["glyf"])
        if ink(self.face.getGlyphSet(), ours) is not None:
            pen.addComponent(ours, (1, 0, 0, 1, move, 0))
        name = self.add(hint, pen.glyph(), office)
        self.copies.append(f"{name}\t{ours}\t{move}")
        return name

    def gap(self, office: str, what: str) -> None:
        code = self.code.get(office)
        self.gaps.append(f"{f'U+{code:04X}' if code is not None else '-'}\t{what}")

    def exact_slots(
        self,
        office: str,
        records: Sequence[Any],
        theirs: Any,  # noqa: ANN401 - a fontTools table
        axis: str,
        picked: Mapping[int, str],
    ) -> set[int]:
        """The variant slot numbers of `office` drawn by `weighed`: the display slot of an n-ary
        operator, or every vertical variant slot of a radical that is not assembled from parts."""
        code = self.code.get(office)
        if axis != "Vert" or not self.nary or code is None:
            return set()
        if code in self.operators:
            slot = self.display_slot(office, records)
            return {slot} if slot is not None else set()
        if code in self.radicals:
            return {
                number
                for number, record in enumerate(records)
                if record.VariantGlyph != office
                and not self.ours(record.VariantGlyph)
                and (
                    number in picked
                    or not self.reaches(theirs.GlyphAssembly, record.AdvanceMeasurement)
                )
            }
        return set()

    def construction(self, office: str, base: str, theirs: Any, axis: str, their_base: str) -> Any:  # noqa: ANN401
        """FACE's construction of `base` from the Office construction of `office` and the borrowed
        font's construction `theirs` of the same character, whose base glyph is `their_base`."""
        made: Any = otTables.MathGlyphConstruction()
        variants = getattr(self.office_variants, f"{axis}GlyphConstruction")[
            self.index(axis, office)
        ]
        records_of = variants.MathGlyphVariantRecord
        code = self.code.get(office)
        exact = axis == "Vert" and bool(self.nary) and code in (self.operators | self.radicals)
        initial_picks = self.picks(records_of, office, theirs, axis, their_base)
        weighed_slots = self.exact_slots(office, records_of, theirs, axis, initial_picks)
        picks = (
            self.picks(records_of, office, theirs, axis, their_base, weighed_slots)
            if weighed_slots
            else initial_picks
        )
        records = []
        for number, record in enumerate(records_of):
            hint = f"{base}.{axis[0].lower()}{number}"
            glyph = None
            if record.VariantGlyph == office:
                glyph = base
                if exact and code is not None and base not in self.redrawn:
                    self.redrawn.add(base)
                    self.weighed(code, office, base, hint)
            elif (
                number in weighed_slots and code is not None and not self.ours(record.VariantGlyph)
            ):
                glyph = self.weighed(code, record.VariantGlyph, None, hint)
            if glyph is None:
                glyph = self.slot(record, picks.get(number), (office, theirs, axis), hint)
            if glyph is not None:
                found: Any = otTables.MathGlyphVariantRecord()
                found.VariantGlyph, found.AdvanceMeasurement = glyph, record.AdvanceMeasurement
                records.append(found)
        made.MathGlyphVariantRecord, made.VariantCount = records, len(records)
        made.GlyphAssembly = self.assembly(office, variants.GlyphAssembly, theirs, base, axis)
        return made

    def size(self, name: str, axis: str) -> float:
        """The scaled length along `axis` of the ink of the borrowed glyph `name`."""
        return extent(ink(self.their_set, name), axis) * self.scale

    def picks(
        self,
        records: Sequence[Any],
        office: str,
        theirs: Any,  # noqa: ANN401 - a fontTools table
        axis: str,
        their_base: str,
        skipped: frozenset[int] | set[int] = frozenset(),
    ) -> dict[int, str]:
        """The borrowed variant that stands in for each Office variant that FACE lacks, by the size
        of its ink along the axis and then across; none for the variants in `skipped`, which an
        exact-height glyph draws."""
        slots = [
            (
                number,
                float(record.AdvanceMeasurement),
                extent(ink(self.office_set, record.VariantGlyph), across(axis)),
            )
            for number, record in enumerate(records)
            if record.VariantGlyph != office
            and not self.ours(record.VariantGlyph)
            and number not in skipped
        ]
        options = [
            (glyph, self.size(glyph, axis), self.size(glyph, across(axis)))
            for glyph in (record.VariantGlyph for record in theirs.MathGlyphVariantRecord)
            if glyph != their_base
        ]
        return matching(slots, [option for option in options if option[1] > 0])

    def slot(
        self,
        record: Any,  # noqa: ANN401 - a fontTools table
        pick: str | None,
        construction: tuple[str, Any, str],
        hint: str,
    ) -> str | None:
        """FACE's glyph of the Office variant `record`: the face's own, the borrowed variant
        `pick`, the borrowed parts assembled to its size, or the nearest borrowed variant."""
        office, theirs, axis = construction
        known = self.ours(record.VariantGlyph)
        if known:
            return known[0]
        if pick is not None:
            return self.take(record.VariantGlyph, pick, hint)
        if self.reaches(theirs.GlyphAssembly, record.AdvanceMeasurement):
            return self.assemble(record, theirs.GlyphAssembly, axis, hint)
        options = theirs.MathGlyphVariantRecord
        if not options:
            self.gap(office, f"{axis} variant: the borrowed font has none")
            return None
        size = record.AdvanceMeasurement
        nearest = min(options, key=lambda option: abs(self.size(option.VariantGlyph, axis) - size))
        self.gap(office, f"{axis} variant of {size}: no borrowed glyph or parts of its size")
        return self.take(record.VariantGlyph, nearest.VariantGlyph, hint)

    def reaches(self, parts: Any, size: float) -> bool:  # noqa: ANN401 - a fontTools table
        """Whether the borrowed `parts` (or None) assemble as short as `size` and NEAR more."""
        if parts is None:
            return False
        overlap = self.borrowed.font["MATH"].table.MathVariants.MinConnectorOverlap * self.scale
        return shortest(parts.PartRecords, overlap, self.scale) <= size * (1 + NEAR)

    def part(self, their: str, hint: str) -> str:
        """FACE's glyph of the borrowed part `their`, at its own scaled advance, made once."""
        if their not in self.parts:
            glyph = scaled(self.borrowed.font, their, self.scale)
            advance = round(self.borrowed.font["hmtx"].metrics[their][0] * self.scale)
            self.parts[their] = self.add(hint, glyph, None, advance)
            line = f"{self.parts[their]}\t-\t{self.borrowed.name}\t{their}\t{self.factor}\t0"
            self.listed.append(line)
        return self.parts[their]

    def assemble(self, record: Any, parts: Any, axis: str, hint: str) -> str:  # noqa: ANN401
        """The Office variant `record` as the borrowed `parts` assembled to its size, its ink
        centered on the Office glyph's ink, across and along the axis."""
        overlap = self.borrowed.font["MATH"].table.MathVariants.MinConnectorOverlap * self.scale
        laid_out = laid(parts.PartRecords, record.AdvanceMeasurement, overlap, self.scale)
        placed = []
        for part, at in laid_out:
            name = self.part(part.glyph, f"{hint}.p")
            box = ink(self.face.getGlyphSet(), name) or (0, 0, 0, 0)
            placed.append((name, (0, at - box[1]) if axis == "Vert" else (at - box[0], 0)))
        moves = self.centering(record.VariantGlyph, placed, axis)
        pen = TTGlyphPen(self.face["glyf"])
        cells = []
        for name, (x, y) in placed:
            dx, dy = round(x + moves[0]), round(y + moves[1])
            pen.addComponent(name, (1, 0, 0, 1, dx, dy))
            cells.append(f"{name}@{dx},{dy}")
        made = self.add(hint, pen.glyph(), record.VariantGlyph)
        self.assembled.append("\t".join([made, *cells]))
        return made

    def centering(
        self, office: str, placed: Sequence[tuple[str, tuple[float, float]]], axis: str
    ) -> tuple[float, float]:
        """The move that centers the ink of the `placed` parts on the Office glyph's ink: across,
        and along a vertical axis too."""
        glyphs = self.face.getGlyphSet()
        boxes = []
        for name, (x, y) in placed:
            box = ink(glyphs, name)
            if box is not None:
                boxes.append((box[0] + x, box[1] + y, box[2] + x, box[3] + y))
        theirs = ink(self.office_set, office)
        if not boxes or theirs is None:
            return 0.0, 0.0
        left, bottom = min(box[0] for box in boxes), min(box[1] for box in boxes)
        right, top = max(box[2] for box in boxes), max(box[3] for box in boxes)
        across = (theirs[0] + theirs[2]) / 2 - (left + right) / 2
        along = (theirs[1] + theirs[3]) / 2 - (bottom + top) / 2 if axis == "Vert" else 0.0
        return across, along

    def assembly(self, office: str, parts: Any, theirs: Any, base: str, axis: str) -> Any:  # noqa: ANN401
        """FACE's assembly from the Office assembly `parts` and the borrowed font's, or None."""
        if parts is None:
            return None
        their_parts = theirs.GlyphAssembly.PartRecords if theirs.GlyphAssembly else []
        found = [matched(parts.PartRecords, index, their_parts) for index in range(parts.PartCount)]
        if any(part is None for part in found):
            self.gap(office, f"{axis} assembly: the borrowed font has no parts in its places")
            return None
        made: Any = otTables.GlyphAssembly()
        made.ItalicsCorrection = value(parts.ItalicsCorrection.Value)
        made.PartRecords = []
        for index, (part, their) in enumerate(zip(parts.PartRecords, found, strict=True)):
            known = self.ours(part.glyph)
            hint = f"{base}.{axis[0].lower()}p{index}"
            record = copy.copy(part)
            record.glyph = known[0] if known else self.take(part.glyph, their.glyph, hint)
            made.PartRecords.append(record)
        made.PartCount = len(made.PartRecords)
        return made

    def index(self, axis: str, office: str) -> int:
        return getattr(self.office_variants, f"{axis}GlyphCoverage").glyphs.index(office)

    @property
    def office_variants(self) -> Any:  # noqa: ANN401 - a fontTools table
        return self.office["MATH"].table.MathVariants

    def constructions(self, axis: str) -> list[tuple[str, Any]]:
        """FACE's constructions along `axis` (Vert or Horiz), by base glyph."""
        theirs: Any = self.borrowed.font["MATH"].table.MathVariants
        by_glyph = dict(
            zip(
                getattr(theirs, f"{axis}GlyphCoverage").glyphs,
                getattr(theirs, f"{axis}GlyphConstruction"),
                strict=True,
            )
        )
        their_cmap = self.borrowed.font.getBestCmap() or {}
        found = []
        for office in getattr(self.office_variants, f"{axis}GlyphCoverage").glyphs:
            code = self.code.get(office)
            their = by_glyph.get(their_cmap.get(code)) if code is not None else None
            if their is None or not self.ours(office):
                self.gap(office, f"{axis} construction: the borrowed font or the face lacks it")
                continue
            their_base = their_cmap[code] if code is not None else ""
            found += [
                (base, self.construction(office, base, their, axis, their_base))
                for base in self.ours(office)
            ]
        return found

    def forms(self, tag: str) -> list[tuple[str, list[str]]]:
        """FACE's forms of the Office feature `tag`, by source glyph in FACE's glyph order."""
        found: dict[str, list[str]] = {}
        for source, targets in forms_of(self.office, tag).items():
            for ours in self.ours(source):
                made = [
                    self.form(tag, source, ours, target, n) for n, target in enumerate(targets, 1)
                ]
                if all(made):
                    found.setdefault(ours, [name for name in made if name])
                else:
                    self.gap(source, f"{tag}: a form without a glyph of its own")
        place = {name: index for index, name in enumerate(self.order)}
        return sorted(found.items(), key=lambda item: place[item[0]])

    def form(self, tag: str, source: str, ours: str, target: str, number: int) -> str | None:
        """FACE's glyph of the form `target` of the Office glyph `source`: the face's own, a copy
        of `ours`, or for a dotless form the borrowed font's dotless form of the same character."""
        known = self.ours(target)
        if known:
            return known[0]
        hint = f"{ours}.{tag}{number}"
        if tag != "dtls":
            return self.copied(target, source, ours, hint)
        code = self.code.get(source)
        their = (self.borrowed.font.getBestCmap() or {}).get(code) if code is not None else None
        found = self.their_forms.get(their or "")
        return self.take(target, found[0], hint) if found else None

    def glyph_info(self) -> Any:  # noqa: ANN401 - a fontTools table
        """FACE's italic corrections, top accent places, math kerns and extended shapes."""
        info: Any = self.office["MATH"].table.MathGlyphInfo
        made: Any = otTables.MathGlyphInfo()
        made.MathItalicsCorrectionInfo = self.values(
            info.MathItalicsCorrectionInfo,
            otTables.MathItalicsCorrectionInfo(),
            ("Coverage", "ItalicsCorrection", "ItalicsCorrectionCount"),
        )
        made.MathTopAccentAttachment = self.values(
            info.MathTopAccentAttachment,
            otTables.MathTopAccentAttachment(),
            ("TopAccentCoverage", "TopAccentAttachment", "TopAccentAttachmentCount"),
        )
        made.MathKernInfo = self.values(
            info.MathKernInfo,
            otTables.MathKernInfo(),
            ("MathKernCoverage", "MathKernInfoRecords", "MathKernCount"),
        )
        shapes = info.ExtendedShapeCoverage.glyphs if info.ExtendedShapeCoverage else []
        names = self.keyed(shapes, shapes)[0]
        made.ExtendedShapeCoverage = coverage(names) if names else None
        return made

    def values(self, office: Any, made: Any, fields: tuple[str, str, str]) -> Any:  # noqa: ANN401
        """`made` with FACE's records of the Office glyph info table `office` (its coverage, records
        and count in `fields`), without device tables; None without any."""
        if office is None:
            return None
        cover, records, count = fields
        names, found = self.keyed(getattr(office, cover).glyphs, getattr(office, records))
        if not names:
            return None
        setattr(made, cover, coverage(names))
        setattr(made, records, [plain(record) for record in found])
        setattr(made, count, len(names))
        return made

    def keyed(self, glyphs: Sequence[str], records: Sequence[Any]) -> tuple[list[str], list[Any]]:
        """FACE's glyphs of the Office `glyphs`, each with its record, in FACE's glyph order."""
        found: dict[str, Any] = {}
        for office, record in zip(glyphs, records, strict=True):
            for ours in self.ours(office):
                found.setdefault(ours, record)
        place = {name: index for index, name in enumerate(self.order)}
        names = sorted(found, key=place.__getitem__)
        return names, [found[name] for name in names]

    def variants(self, built: dict[str, list[tuple[str, Any]]]) -> Any:  # noqa: ANN401
        made: Any = otTables.MathVariants()
        made.MinConnectorOverlap = self.office_variants.MinConnectorOverlap
        place = {name: index for index, name in enumerate(self.order)}
        for axis in AXES:
            found = sorted(dict(built[axis]).items(), key=lambda item: place[item[0]])
            setattr(made, f"{axis}GlyphCoverage", coverage(name for name, _ in found))
            setattr(made, f"{axis}GlyphConstruction", [construction for _, construction in found])
            setattr(made, f"{axis}GlyphCount", len(found))
        return made

    def build(self) -> None:
        """Adds the glyphs, the `MATH` table and the forms' `GSUB` to FACE."""
        if "GSUB" in self.face:
            raise SystemExit("the face has a GSUB of its own, which the forms would replace")
        built = {axis: self.constructions(axis) for axis in AXES}
        forms = {tag: self.forms(tag) for tag in FEATURES}
        self.face.setGlyphOrder(self.order)
        table: Any = otTables.MATH()
        table.Version = 0x00010000
        table.MathConstants = plain(self.office["MATH"].table.MathConstants)
        table.MathGlyphInfo = self.glyph_info()
        table.MathVariants = self.variants(built)
        self.face["MATH"] = newTable("MATH")
        self.face["MATH"].table = table
        features = feature_text(office_scripts(self.office), forms)
        if features:
            addOpenTypeFeaturesFromString(self.face, features, tables=["GSUB"])


def feature_text(scripts: Sequence[str], forms: dict[str, list[tuple[str, list[str]]]]) -> str:
    """The features of `forms` in the feature file syntax, in each of `scripts`."""
    lines = [f"languagesystem {script} dflt;" for script in scripts]
    for tag, rules in forms.items():
        if not rules or not scripts:
            continue
        lines.append(f"feature {tag} {{")
        for source, targets in rules:
            if tag == "ssty":
                lines.append(f"  sub {source} from [{' '.join(targets)}];")
            else:
                lines.append(f"  sub {source} by {targets[0]};")
        lines.append(f"}} {tag};")
    return "\n".join(lines) + "\n" if len(lines) > len(scripts) else ""


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="math_table.py")
    parser.add_argument("out")
    parser.add_argument("office")
    parser.add_argument("face")
    parser.add_argument("--font", nargs=3, required=True, metavar=("NAME", "FILE", "FACTOR"))
    parser.add_argument("--nary", nargs=2, action="append", default=[], metavar=("NAME", "FILE"))
    parser.add_argument("--weight", type=float, default=0.0)
    parser.add_argument("--operators", default="")
    parser.add_argument("--radicals", default="")
    arguments = parser.parse_args(argv)
    name, path, factor = arguments.font
    face = TTFont(arguments.face)
    borrowed = Borrowed(name, open_face(path), float(factor))
    nary = [Borrowed(shown, open_face(file), 1.0) for shown, file in arguments.nary]
    operators = frozenset(
        int(code.removeprefix("U+"), 16) for code in arguments.operators.split(",") if code
    )
    radicals = frozenset(
        int(code.removeprefix("U+"), 16) for code in arguments.radicals.split(",") if code
    )
    math = Math(
        face,
        open_face(arguments.office),
        borrowed,
        factor,
        (nary, arguments.weight, operators),
        radicals,
    )
    math.build()
    os.makedirs(arguments.out, exist_ok=True)
    target = os.path.join(arguments.out, os.path.basename(arguments.face))
    face.save(target)
    lists = (
        ("math", math.listed),
        ("nary", math.nary_lines),
        ("copies", math.copies),
        ("assembled", math.assembled),
        ("math-gaps", math.gaps),
    )
    for end, lines in lists:
        with open(f"{target}.{end}.tsv", "w") as file:
            file.write("".join(line + "\n" for line in lines))
    fonts = collections.Counter(line.split("\t")[2] for line in [*math.listed, *math.nary_lines])
    print(
        f"{os.path.basename(target)}: "
        + ", ".join(f"{count} from {font}" for font, count in fonts.items())
        + f", {len(math.copies)} copied forms, {len(math.assembled)} assembled variants,"
        f" {len(math.gaps)} gaps"
    )


if __name__ == "__main__":
    main()
