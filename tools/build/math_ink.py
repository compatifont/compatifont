"""math_ink.py OFFICE FACE --limit L --along A --font NAME FILE FACTOR [--nary NAME FILE...
--weight W --operators U+XXXX,...] [--center C] [--signs U+XXXX,...] [--each]: checks the sizes of
the math signs and variants of a face with a `MATH` table, such as Caladea Math CF, against the
Office face's, by the ink of each glyph, in em, and with `--center` the places of the signs.

- A sign is a math symbol (Unicode category Sm) whose Office glyph is in a coverage of the Office
  `MATH` table, or a character of `--signs`, that both faces map with ink. Its ink width and its
  ink height each over the Office glyph's must be within L of 1.
- A slot is a variant record of an Office construction (of a glyph that grows taller or wider) of
  a character that FACE maps, with FACE's record of the same size in its construction of that
  character. Its ink length along the axis over the Office glyph's must be within A of 1, and its
  length across within L.
- The base slot of a construction (the Office glyph of the character itself) is FACE's glyph of
  the character, also where FACE has no construction of it.
- A sign or a slot that misses a limit (or a slot that FACE lacks) fails only when the borrowed
  font FILE (NAME, at its one factor FACTOR) could meet the limits by the order of
  `math_table.py`: with its glyph of the character for a sign and a base slot; for a larger slot,
  with a variant of its construction of the character other than that glyph, which is in the base
  slot, or, where no such variant is within A along, with its parts, when they assemble as short
  as the slot and A more and their union is within L across. Else it is a gap: the build, which
  scales each borrowed glyph by its font's one factor only, cannot meet it.
- With `--center C`, the middle of each sign's ink, up and down, must be within C em of the middle
  of the Office sign's ink; on the math axis for the signs that the Office face centers there. A
  sign that misses it fails when the borrowed font draws the character, whose glyph the build may
  move up or down, and is a gap when not. The n-ary operators of `--operators` have no such row
  with `--nary`: theirs follow.
- With `--nary`, each glyph that a layout draws of each n-ary operator of `--operators`, its own
  glyph and its display variant (the first Office variant at least `DisplayOperatorMinHeight`
  tall), must have the bottom and the top of the box of its points (which the layout reads)
  within one unit of the Office glyph's, and its stroke (twice its area over the length of its
  outline) within W of the Office glyph's, as a share. A glyph that misses the box fails; one that
  misses the stroke fails when a glyph of the operator of a `--nary` font, its own or a variant,
  scaled to the Office height, is within W of the stroke and within L across, and is a gap when
  none is. The bottom and the top are printed in units of the face, the stroke as a share off.

Prints a line of each failing slot and sign and each gap (with `--each` of every one) with its
ratios and the counts that pass, fail and are gaps with the largest share off of those that are
no gaps, never a size of the Office face; exits with 1 when one fails. OFFICE may be FILE#N, the
N-th face of a collection, counted from 0.

`uv run python3 -I -B tools/build/math_ink.py OFFICE FACE --limit L --along A --font NAME FILE
FACTOR [--nary NAME FILE... --weight W --operators U+XXXX,...] [--center C] [--signs U+XXXX,...]
[--each]`
"""

import argparse
import collections
import itertools
import os
import sys
import unicodedata
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from typing import Any

from fontTools.pens.areaPen import AreaPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.perimeterPen import PerimeterPen
from fontTools.ttLib import TTFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from face_file import open_face

AXES = ("Vert", "Horiz")
EXTENDER = 1
# The most, in units of the face, by which the bottom or the top of an n-ary glyph's box may miss
# the Office glyph's.
BOX = 1
Box = tuple[float, float, float, float]


class Face:
    """A face's character map, `MATH` constructions and the ink boxes of its glyphs in em, at a
    factor."""

    def __init__(self, font: TTFont, factor: float = 1.0) -> None:
        self.font, self.glyphs = font, font.getGlyphSet()
        self.cmap: dict[int, str] = font.getBestCmap() or {}
        head: Any = font["head"]
        self.scale = factor / head.unitsPerEm
        self.math = font["MATH"].table if "MATH" in font else None

    def ink(self, name: str) -> Box | None:
        """The ink box of the glyph `name` in em, components drawn, or None without ink."""
        if name not in self.glyphs:
            return None
        pen = BoundsPen(self.glyphs)
        self.glyphs[name].draw(pen)
        if pen.bounds is None:
            return None
        left, bottom, right, top = pen.bounds
        return left * self.scale, bottom * self.scale, right * self.scale, top * self.scale

    def points(self, name: str) -> tuple[int, int, int, int]:
        """The box of the points of the TrueType glyph `name`, control points too, in units."""
        glyf: Any = self.font["glyf"]
        glyph = glyf[name]
        glyph.recalcBounds(glyf)
        return glyph.xMin, glyph.yMin, glyph.xMax, glyph.yMax

    def stroke(self, name: str) -> float:
        """The mean width of the strokes of the glyph `name`: twice the area of its ink over the
        length of its outline, in units."""
        area, perimeter = AreaPen(self.glyphs), PerimeterPen(self.glyphs)
        self.glyphs[name].draw(area)
        self.glyphs[name].draw(perimeter)
        return 2 * abs(area.value) / perimeter.value if perimeter.value else 0.0

    def operator_glyphs(self, code: int) -> list[str]:
        """The glyph of `code` and its vertical variants."""
        name = self.cmap.get(code)
        if name is None:
            return []
        construction = self.constructions("Vert").get(name)
        records = getattr(construction, "MathGlyphVariantRecord", [])
        return [name, *(r.VariantGlyph for r in records if r.VariantGlyph != name)]

    def constructions(self, axis: str) -> dict[str, Any]:
        """Each glyph that grows along `axis` with its construction."""
        variants = getattr(self.math, "MathVariants", None)
        coverage = getattr(variants, f"{axis}GlyphCoverage", None)
        if coverage is None:
            return {}
        built = getattr(variants, f"{axis}GlyphConstruction")
        return dict(zip(coverage.glyphs, built, strict=True))

    def covered(self) -> set[str]:
        """The glyphs of each coverage of the `MATH` table."""
        if self.math is None:
            return set()
        info, variants = self.math.MathGlyphInfo, self.math.MathVariants
        coverages = [
            getattr(info.MathItalicsCorrectionInfo, "Coverage", None),
            getattr(info.MathTopAccentAttachment, "TopAccentCoverage", None),
            info.ExtendedShapeCoverage,
            getattr(info.MathKernInfo, "MathKernCoverage", None),
            getattr(variants, "VertGlyphCoverage", None),
            getattr(variants, "HorizGlyphCoverage", None),
        ]
        return {name for coverage in coverages if coverage is not None for name in coverage.glyphs}


def length(box: Box, axis: str) -> float:
    """The length of `box` along `axis`: its height for Vert, its width for Horiz."""
    return box[3] - box[1] if axis == "Vert" else box[2] - box[0]


def across(axis: str) -> str:
    return "Horiz" if axis == "Vert" else "Vert"


@dataclass
class Result:
    """The judgement of a sign or a slot: its label, its two ratios by name, and its verdict."""

    label: str
    ratios: tuple[tuple[str, float], ...]
    verdict: str

    def line(self) -> str:
        shown = "\t".join(f"{name} {value:.3f}" for name, value in self.ratios)
        return f"{self.label}\t{shown}\t{self.verdict}"


class Check:
    """The signs and slots of FACE against the Office face's, with the borrowed font's sizes."""

    def __init__(
        self,
        office: Face,
        face: Face,
        borrowed: Face,
        limits: tuple[float, float],
        nary: tuple[Sequence[Face], float, set[int]] = ((), 0.0, set()),
        radicals: frozenset[int] | set[int] = frozenset(),
    ) -> None:
        self.office, self.face, self.borrowed = office, face, borrowed
        self.limit, self.along = limits
        self.nary, self.weight, self.operators = nary
        self.radicals = frozenset(radicals)
        self.least = office.math.MathConstants.DisplayOperatorMinHeight if office.math else 0

    def sign_codes(self, extra: set[int]) -> list[int]:
        """The math symbols of the Office `MATH` coverages and the characters of `extra`."""
        covered = self.office.covered()
        found = {
            code
            for code, name in self.office.cmap.items()
            if name in covered and unicodedata.category(chr(code)) == "Sm"
        }
        return sorted(found | extra)

    def fits(self, ratios: tuple[float, float], along: float) -> bool:
        """Whether `ratios` (along an axis and across it) are within `along` and the limit."""
        return abs(ratios[0] - 1) <= along and abs(ratios[1] - 1) <= self.limit

    def signs(self, extra: set[int]) -> Iterator[Result]:
        for code in self.sign_codes(extra):
            if code not in self.office.cmap or code not in self.face.cmap:
                continue
            theirs, ours = (
                self.office.ink(self.office.cmap[code]),
                self.face.ink(self.face.cmap[code]),
            )
            if theirs is None or ours is None:
                continue
            height, width = ratios(ours, theirs, "Vert")
            borrowed = self.borrowed.ink(self.borrowed.cmap.get(code, ""))
            can = borrowed is not None and self.fits(ratios(borrowed, theirs, "Vert"), self.limit)
            verdict = verdict_of(self.fits((height, width), self.limit), can)
            yield Result(f"sign U+{code:04X}", (("width", width), ("height", height)), verdict)

    def centers(self, extra: set[int], limit: float) -> Iterator[Result]:
        """Each sign's middle of its ink, up and down, less the Office sign's, in em."""
        for code in self.sign_codes(extra):
            if self.nary and code in (self.operators | self.radicals):
                continue
            theirs = self.office.ink(self.office.cmap.get(code, ""))
            ours = self.face.ink(self.face.cmap.get(code, ""))
            if theirs is None or ours is None:
                continue
            off = (ours[1] + ours[3]) / 2 - (theirs[1] + theirs[3]) / 2
            can = self.borrowed.ink(self.borrowed.cmap.get(code, "")) is not None
            verdict = verdict_of(abs(off) <= limit, can)
            yield Result(f"middle U+{code:04X}", (("off", off),), verdict)

    def borrowed_reaches(self, code: int, axis: str, theirs: Box, base: bool) -> bool:
        """Whether the borrowed font could fill the slot of the Office ink `theirs` by the order of
        `math_table.py`: the base slot with its glyph of `code`; a larger slot with a variant of
        its construction other than that glyph within A along and the limit across, or, where it
        has no variant within A along, with parts that assemble as short and are within the limit
        across."""
        return self.reaches(self.borrowed, code, axis, theirs, base)

    def reaches(self, borrowed: Face, code: int, axis: str, theirs: Box, base: bool) -> bool:
        """`borrowed_reaches` with the font `borrowed`."""
        name = borrowed.cmap.get(code, "")
        if base:
            box = borrowed.ink(name)
            return box is not None and self.fits(ratios(box, theirs, axis), self.along)
        construction = borrowed.constructions(axis).get(name)
        if construction is None:
            return False
        glyphs = [
            r.VariantGlyph for r in construction.MathGlyphVariantRecord if r.VariantGlyph != name
        ]
        found = [ratios(box, theirs, axis) for box in map(borrowed.ink, glyphs) if box]
        near = [side for along, side in found if abs(along - 1) <= self.along]
        if near:
            return any(abs(side - 1) <= self.limit for side in near)
        assembly = construction.GlyphAssembly
        if assembly is None or self.shortest(assembly.PartRecords, borrowed) > length(
            theirs, axis
        ) * (1 + self.along):
            return False
        boxes = [box for box in map(borrowed.ink, (p.glyph for p in assembly.PartRecords)) if box]
        low, high = (0, 2) if axis == "Vert" else (1, 3)
        side = max(box[high] for box in boxes) - min(box[low] for box in boxes)
        return abs(side / length(theirs, across(axis)) - 1) <= self.limit

    def shortest(self, parts: Sequence[Any], borrowed: Face | None = None) -> float:
        """The length in em of the shortest assembly of the borrowed `parts` (of `borrowed`, the
        borrowed font by default): those that are no extenders, at their connectors' largest
        overlaps."""
        kept = [part for part in parts if not part.PartFlags & EXTENDER]
        overlaps = sum(
            min(first.EndConnectorLength, then.StartConnectorLength)
            for first, then in itertools.pairwise(kept)
        )
        return (sum(part.FullAdvance for part in kept) - overlaps) * (
            borrowed or self.borrowed
        ).scale

    def slots(self) -> Iterator[Result]:
        reverse = {name: code for code, name in sorted(self.office.cmap.items(), reverse=True)}
        for axis in AXES:
            ours = self.face.constructions(axis)
            for office, construction in self.office.constructions(axis).items():
                code = reverse.get(office)
                if code is None or code not in self.face.cmap:
                    continue
                records = getattr(ours.get(self.face.cmap[code]), "MathGlyphVariantRecord", [])
                for number, record in enumerate(construction.MathGlyphVariantRecord):
                    mine = next(
                        (
                            r.VariantGlyph
                            for r in records
                            if r.AdvanceMeasurement == record.AdvanceMeasurement
                        ),
                        None,
                    )
                    base = record.VariantGlyph == office
                    if base and mine is None:
                        mine = self.face.cmap[code]
                    label = f"slot U+{code:04X} {axis} {number}"
                    yield self.slot(label, (code, axis, base), record.VariantGlyph, mine)

    def display_slot(self, records: Sequence[Any]) -> int | None:
        """The number of the Office variant that a display draws of an n-ary operator: the first
        at least `DisplayOperatorMinHeight` tall."""
        return next(
            (n for n, record in enumerate(records) if record.AdvanceMeasurement >= self.least),
            None,
        )

    def radical_assembled(self, code: int, size: int) -> bool:
        """Whether `math_table.py` assembles the variant slot of `size` for `code`: no borrowed
        variant is within `along` of `size`, and the borrowed assembly reaches `size`."""
        name = self.borrowed.cmap.get(code, "")
        construction = self.borrowed.constructions("Vert").get(name)
        assembly = getattr(construction, "GlyphAssembly", None)
        if construction is None or assembly is None:
            return False
        target = size * self.office.scale
        glyphs = [
            r.VariantGlyph for r in construction.MathGlyphVariantRecord if r.VariantGlyph != name
        ]
        if any(
            box is not None and abs(length(box, "Vert") / target - 1) <= self.along
            for box in map(self.borrowed.ink, glyphs)
        ):
            return False
        return self.shortest(assembly.PartRecords) <= target * (1 + self.along)

    def nary_glyphs(self) -> Iterator[tuple[int, int, str, str | None]]:
        """Each glyph that a layout draws of each n-ary operator and each non-assembled radical
        variant: the character, the slot, the Office glyph and FACE's glyph of the same size."""
        for code in sorted(self.operators | self.radicals):
            office, ours = self.office.cmap.get(code), self.face.cmap.get(code)
            if office is None or ours is None:
                continue
            yield code, 0, office, ours
            records = getattr(
                self.office.constructions("Vert").get(office), "MathGlyphVariantRecord", []
            )
            mine = getattr(self.face.constructions("Vert").get(ours), "MathGlyphVariantRecord", [])
            if code in self.operators:
                shown = self.display_slot(records)
                numbers = [shown] if shown else []
            else:
                numbers = [
                    n
                    for n, record in enumerate(records)
                    if record.VariantGlyph != office
                    and not self.radical_assembled(code, record.AdvanceMeasurement)
                ]
            for number in numbers:
                size = records[number].AdvanceMeasurement
                found = next((r.VariantGlyph for r in mine if r.AdvanceMeasurement == size), None)
                yield code, number, records[number].VariantGlyph, found

    def nary_rows(self) -> Iterator[Result]:
        """The box and the stroke of each glyph that a layout draws of each n-ary operator."""
        for code, number, office, mine in self.nary_glyphs():
            label = f"nary U+{code:04X} {number}"
            theirs, weight = self.office.points(office), self.office.stroke(office)
            if mine is None:
                yield Result(label, (("bottom", 0.0), ("top", 0.0), ("stroke", -1.0)), "fails")
                continue
            ours = self.face.points(mine)
            bottom, top = ours[1] - theirs[1], ours[3] - theirs[3]
            share = self.face.stroke(mine) / weight - 1
            boxed = abs(bottom) <= BOX and abs(top) <= BOX
            if not boxed:
                verdict = "fails"
            else:
                can = self.weighable(code, theirs, weight)
                verdict = verdict_of(abs(share) <= self.weight, can)
            yield Result(label, (("bottom", bottom), ("top", top), ("stroke", share)), verdict)

    def weighable(self, code: int, theirs: tuple[int, int, int, int], weight: float) -> bool:
        """Whether a glyph of the operator `code` of a `--nary` font, scaled to the height of the
        Office box `theirs`, is within W of the Office stroke `weight` and within L across."""
        height, width = theirs[3] - theirs[1], theirs[2] - theirs[0]
        for font in self.nary:
            for name in font.operator_glyphs(code):
                box = font.ink(name)
                if box is None or box[3] <= box[1]:
                    continue
                scale = height / ((box[3] - box[1]) / font.scale)
                side = (box[2] - box[0]) / font.scale * scale / width
                share = font.stroke(name) * scale / weight - 1
                if abs(share) <= self.weight and abs(side - 1) <= self.limit:
                    return True
        return False

    def slot(
        self, label: str, where: tuple[int, str, bool], office: str, mine: str | None
    ) -> Result:
        """The slot of the Office glyph `office` with FACE's glyph `mine`: the base slot (the
        glyph of the character itself) or a larger one."""
        code, axis, base = where
        theirs = self.office.ink(office)
        ours = self.face.ink(mine) if mine is not None else None
        if theirs is None:
            return Result(label, (("along", 1.0), ("across", 1.0)), "passes")
        found = ratios(ours, theirs, axis) if ours is not None else (0.0, 0.0)
        can = self.borrowed_reaches(code, axis, theirs, base)
        verdict = verdict_of(self.fits(found, self.along), can)
        return Result(label, (("along", found[0]), ("across", found[1])), verdict)


def ratios(ours: Box, theirs: Box, axis: str) -> tuple[float, float]:
    """The lengths of `ours` over those of `theirs`, along `axis` and across it."""
    return tuple(length(ours, way) / length(theirs, way) for way in (axis, across(axis)))  # type: ignore[return-value]


def verdict_of(fits: bool, can: bool) -> str:
    """Passes when it fits; else fails when the borrowed font could fit, and is a gap when not."""
    return "passes" if fits else "fails" if can else "gap"


def codes_of(text: str) -> set[int]:
    """The characters of U+XXXX,..."""
    return {int(code.removeprefix("U+"), 16) for code in text.split(",") if code}


def summary(kind: str, names: tuple[str, ...], results: Sequence[Result], aim: float = 1.0) -> str:
    """The counts of `results` by verdict and the largest distance from `aim` of each value (a
    share off of each ratio, or an offset in em with `aim` 0) of those that are no gaps."""
    counts = collections.Counter(result.verdict for result in results)
    judged = [result for result in results if result.verdict != "gap"]
    offs = [
        f"{name} {max((abs(r.ratios[index][1] - aim) for r in judged), default=0):.3f}"
        for index, name in enumerate(names)
    ]
    return (
        f"{kind}: {counts['passes']} pass, {counts['fails']} fail, {counts['gap']} gaps;"
        f" largest off: {', '.join(offs)}"
    )


def main(argv: Sequence[str] | None = None, write: Callable[[str], None] = print) -> None:
    parser = argparse.ArgumentParser(prog="math_ink.py")
    parser.add_argument("office")
    parser.add_argument("face")
    parser.add_argument("--limit", type=float, required=True)
    parser.add_argument("--along", type=float, required=True)
    parser.add_argument("--font", nargs=3, required=True, metavar=("NAME", "FILE", "FACTOR"))
    parser.add_argument("--nary", nargs=2, action="append", default=[], metavar=("NAME", "FILE"))
    parser.add_argument("--weight", type=float, default=0.0)
    parser.add_argument("--operators", default="")
    parser.add_argument("--radicals", default="")
    parser.add_argument("--center", type=float)
    parser.add_argument("--signs", default="")
    parser.add_argument("--each", action="store_true")
    arguments = parser.parse_args(argv)
    office, face = Face(open_face(arguments.office)), Face(TTFont(arguments.face))
    if office.math is None or face.math is None:
        sys.exit("both faces need a MATH table")
    _, file, factor = arguments.font
    borrowed = Face(open_face(file), float(factor))
    nary = [Face(open_face(path)) for _, path in arguments.nary]
    limits = (arguments.limit, arguments.along)
    operators = codes_of(arguments.operators)
    radicals = codes_of(arguments.radicals)
    check = Check(office, face, borrowed, limits, (nary, arguments.weight, operators), radicals)
    extra = codes_of(arguments.signs)
    signs = list(check.signs(extra))
    centers = [] if arguments.center is None else list(check.centers(extra, arguments.center))
    slots = list(check.slots())
    nary_rows = list(check.nary_rows()) if nary else []
    results = [*signs, *centers, *slots, *nary_rows]
    for result in results:
        if arguments.each or result.verdict != "passes":
            write(result.line())
    write(summary("signs", ("width", "height"), signs))
    if arguments.center is not None:
        write(summary("middles", ("off",), centers, 0.0))
    write(summary("slots", ("along", "across"), slots))
    if nary:
        write(summary("nary", ("bottom", "top", "stroke"), nary_rows, 0.0))
    sys.exit(1 if any(r.verdict == "fails" for r in results) else 0)


if __name__ == "__main__":
    main()
