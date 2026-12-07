"""borrowed_glyphs.py OUT OFFICE FACE --font NAME PATTERN FACTORS...: gives the empty glyphs of a
face the outlines of the fonts that it borrows from, each font scaled by one factor for the style.

FACE is a face of a draft (`open_draft.py --fill`), OFFICE the Office face of its style. Each
glyph of a character that the face maps, that has no outline and whose Office glyph has one takes
the outline of the first borrowed font (in the order of the `--font` options) that draws the
character: the font's glyph with its components decomposed, scaled on both axes by the font's
factor for the face's style times the face's units per em over the font's, each point rounded to
a whole unit, and moved across only, so that its left edge is the Office glyph's left side
bearing; the advance stays. PATTERN is the font's file with `{}` for the style (Regular, Bold,
Italic or BoldItalic) and FACTORS its four factors in that order, the ratio of sizes in em that
`borrowed_scale.py` measures, `-` for a style that the font being built has no face of, or
`none` for a style that the borrowed font has no face of, which then gives that style nothing. The
style of FACE is the end of its file name.

With `--replace NAME U+XXXX,...`, the font NAME also draws the listed characters where the face
has glyphs of its own, such as Caladea Math CF's math signs from STIX Two Math: each such glyph
takes that font's outline at its factor, centered across on the Office glyph's ink. With `--only
NAME U+XXXX,...`, the font NAME draws the listed characters only, such as the digits of Noto
Sans NKo without its Arabic signs; the next font draws the others. With `--center NAME
U+XXXX,...`, the glyph that the font NAME gives each listed character is centered on the Office
glyph's ink across and also up or down, by one move of its own outline (Caladea Math CF's math
signs, whose middles then sit where Cambria Math's do, on its math axis for most).

A font with `CFF ` outlines gives each cubic curve as quadratic curves within one unit of the face
(fontTools' `cu2qu`, the outer contours turned clockwise), as step 0 does for a base.

Writes the face to OUT under its file name and FACE.borrowed.tsv beside it, one line per glyph:
the glyph's name, its character, the font's name, the font's glyph, the factor and the move
across, and for a centered glyph the move up, which `outline_check.py --borrowed` checks. Prints
per font the count of glyphs.

`uv run -q --with fonttools python3 -I -B borrowed_glyphs.py OUT OFFICE FACE --font Lato
FOLDER/Lato-{}.ttf 0.926,0.927,0.927,0.929 --font ... [--replace NAME U+XXXX,...] [--only NAME
U+XXXX,...] [--center NAME
U+XXXX,...]`
"""

import argparse
import itertools
import os
import sys
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_draft import clone_glyph

STYLES = ("Regular", "Bold", "Italic", "BoldItalic")


# The largest distance in units of the face between a borrowed cubic curve and the quadratic
# curves that draw it, as in step 0 (`base_faces.py`).
CURVE_ERROR = 1.0


@dataclass(frozen=True)
class Borrowed:
    """A font that a face borrows glyphs from, at its one factor for the face's style."""

    name: str
    font: TTFont
    factor: float
    replaces: frozenset[int] = frozenset()
    only: frozenset[int] | None = None
    centered: frozenset[int] = frozenset()
    rise: int = 0

    def draws(self, code: int) -> bool:
        """Whether the font draws `code`: it has ink, and the font's `only` lists it."""
        return (self.only is None or code in self.only) and has_ink(self.font, code)


def style_of(path: str) -> str:
    """The style of a face's file, from the end of its name."""
    stem = os.path.basename(path).removesuffix(".ttf")
    found = [
        style for style in ("BoldItalic", "Bold", "Italic", "Regular") if stem.endswith("-" + style)
    ]
    if not found:
        raise SystemExit(f"{path}: no style at the end of its name")
    return found[0]


def scaled(font: TTFont, name: str, scale: float) -> Any:  # noqa: ANN401 - a fontTools glyph
    """The glyph `name` of `font`, components decomposed, scaled by `scale` on both axes about
    its origin, each point rounded to a whole unit; from a font with `CFF ` outlines, each cubic
    curve as quadratic curves within one unit after the scaling."""
    glyph_set = font.getGlyphSet()
    recording = DecomposingRecordingPen(glyph_set)
    glyph_set[name].draw(recording)
    pen = TTGlyphPen(None)
    target: Any = Cu2QuPen(pen, CURVE_ERROR, reverse_direction=True) if "CFF " in font else pen
    recording.replay(TransformPen(target, (scale, 0, 0, scale, 0, 0)))
    glyph: Any = pen.glyph()
    if glyph.numberOfContours > 0:
        glyph.coordinates.toInt()
    return glyph


def has_outline(font: TTFont, name: str) -> bool:
    """Whether the glyph `name` draws ink: a composite glyph, or a simple glyph with a contour of
    more than one point. A contour of one point draws none; Calibri, for one, draws its spaces
    with one."""
    glyph: Any = font["glyf"][name]
    if glyph.numberOfContours < 0:
        return True
    ends = list(glyph.endPtsOfContours) if glyph.numberOfContours else []
    return any(end - before > 1 for before, end in itertools.pairwise([-1, *ends]))


def wanted(face: TTFont, office: TTFont, replaced: Iterable[int] = ()) -> dict[str, int]:
    """The face's empty glyphs, and those of the characters `replaced`, whose Office glyph has an
    outline, each with its lowest character."""
    office_cmap, replaced = office.getBestCmap() or {}, set(replaced)
    found: dict[str, int] = {}
    for code, name in sorted((face.getBestCmap() or {}).items()):
        other = office_cmap.get(code)
        if other is None or not has_outline(office, other):
            continue
        if code in replaced or not has_outline(face, name):
            found.setdefault(name, code)
    return found


def source_of(fonts: Sequence[Borrowed], code: int) -> Borrowed | None:
    """The font that draws `code`: the one that replaces it, else the first that draws it."""
    drawing = [font for font in fonts if font.draws(code)]
    return next((font for font in drawing if code in font.replaces), next(iter(drawing), None))


def placed(glyph: Any, office: TTFont, code: int, centered: bool) -> tuple[int, int]:  # noqa: ANN401
    """The move across of `glyph` and its left side bearing: to the Office glyph's left side
    bearing, or with `centered` its ink centered on the Office glyph's ink."""
    other = (office.getBestCmap() or {})[code]
    side = office["hmtx"].metrics[other][1]
    if not centered:
        return side - glyph.xMin, side
    left, _, right, _ = office_ink(office, code) or (side, 0, side, 0)
    move = round((left + right) / 2 - (glyph.xMin + glyph.xMax) / 2)
    return move, glyph.xMin + move


def risen(glyph: Any, office: TTFont, code: int) -> int:  # noqa: ANN401 - a fontTools glyph
    """The move up of the simple glyph `glyph` that puts the middle of its ink (its curves'
    extremes, not its points') on the middle of the Office glyph's ink, 0 without ink."""
    box = office_ink(office, code)
    pen = BoundsPen(None)
    if glyph.numberOfContours > 0:
        glyph.draw(pen, None)
    if box is None or pen.bounds is None:
        return 0
    return round((box[1] + box[3]) / 2 - (pen.bounds[1] + pen.bounds[3]) / 2)


def office_ink(office: TTFont, code: int) -> tuple[float, float, float, float] | None:
    """The ink box of the Office glyph of `code`, or None without ink."""
    pen = BoundsPen(office.getGlyphSet())
    office.getGlyphSet()[(office.getBestCmap() or {})[code]].draw(pen)
    return pen.bounds


def borrow(face: TTFont, office: TTFont, fonts: Sequence[Borrowed]) -> list[str]:
    """Gives each wanted glyph of `face` its borrowed outline; returns the lines of the list."""
    em = units_per_em(face)
    glyf: Any = face["glyf"]
    hmtx: Any = face["hmtx"]
    lines = []
    replaced = {code for font in fonts for code in font.replaces}
    # Split any glyph shared by a replaced character and another character (such as U+005C and
    # U+00A5 in Windows Japanese fonts) so replacing one does not overwrite the other.
    by_glyph: dict[str, list[int]] = {}
    for code, name in sorted((face.getBestCmap() or {}).items()):
        by_glyph.setdefault(name, []).append(code)
    for name, codes in by_glyph.items():
        if len(codes) > 1 and any(code in replaced for code in codes):
            for code in codes[1:]:
                clone_glyph(face, name, code)
    for name, code in wanted(face, office, replaced).items():
        source = source_of(fonts, code)
        if source is None:
            continue
        their = (source.font.getBestCmap() or {})[code]
        glyph = scaled(source.font, their, source.factor * em / units_per_em(source.font))
        glyph.recalcBounds(glyf)
        centered = code in source.centered
        move, side = placed(glyph, office, code, centered or code in source.replaces)
        rise = risen(glyph, office, code) if centered else source.rise
        glyph.coordinates.translate((move, rise))
        glyph.recalcBounds(glyf)
        glyf[name] = glyph
        hmtx.metrics[name] = (hmtx.metrics[name][0], side)
        line = f"{name}\t{code:04X}\t{source.name}\t{their}\t{source.factor}\t{move}"
        lines.append(f"{line}\t{rise}" if centered or rise else line)
    return lines


def parse_codes(codes: str) -> frozenset[int]:
    """The code points of a comma-separated list of `U+XXXX` or inclusive `U+XXXX-U+YYYY` ranges."""
    found: set[int] = set()
    for item in codes.split(","):
        start_text, sep, end_text = item.partition("-")
        start = int(start_text.removeprefix("U+"), 16)
        end = int(end_text.removeprefix("U+"), 16) if sep else start
        found.update(range(start, end + 1))
    return frozenset(found)


def listed(pairs: Sequence[Sequence[str]]) -> dict[str, frozenset[int]]:
    """The characters of each pair of a font's name and its list U+XXXX[,U+XXXX-U+YYYY,...]."""
    return {name: parse_codes(codes) for name, codes in pairs}


def units_per_em(font: TTFont) -> int:
    head: Any = font["head"]
    return head.unitsPerEm


def has_ink(font: TTFont, code: int) -> bool:
    name = (font.getBestCmap() or {}).get(code)
    return name is not None and has_outline(font, name)


def fonts_of(
    options: Sequence[Sequence[str]],
    style: str,
    replaces: Mapping[str, frozenset[int]] = {},
    only: Mapping[str, frozenset[int]] = {},
    centered: Mapping[str, frozenset[int]] = {},
    rises: Mapping[str, int] = {},
) -> list[Borrowed]:
    """The borrowed fonts of the `--font` options for `style`, each with the characters that
    `replaces` and `centered` give it and the only characters that `only` lets it draw."""
    found = []
    for name, pattern, factors in options:
        values = factors.split(",")
        if len(values) != len(STYLES):
            raise SystemExit(f"{name}: {len(values)} factors, not one for each of {STYLES}")
        value = values[STYLES.index(style)]
        if value == "-":
            raise SystemExit(f"{name}: no factor for {style}")
        if value != "none":
            font = TTFont(pattern.format(style))
            drawn, empty = replaces.get(name, frozenset()), frozenset()
            found.append(
                Borrowed(
                    name,
                    font,
                    float(value),
                    drawn,
                    only.get(name),
                    centered.get(name, empty),
                    rises.get(name, 0),
                )
            )
    return found


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="borrowed_glyphs.py")
    parser.add_argument("out")
    parser.add_argument("office")
    parser.add_argument("face")
    parser.add_argument(
        "--font", nargs=3, action="append", default=[], metavar=("NAME", "PATTERN", "FACTORS")
    )
    for flag in ("--replace", "--only", "--center"):
        parser.add_argument(flag, nargs=2, action="append", default=[], metavar=("NAME", "CODES"))
    parser.add_argument("--rise", nargs=2, action="append", default=[], metavar=("NAME", "UNITS"))
    arguments = parser.parse_args(argv)
    face, office = TTFont(arguments.face), TTFont(arguments.office)
    replaces, only, centered = (
        listed(pairs) for pairs in (arguments.replace, arguments.only, arguments.center)
    )
    rises = {name: int(units) for name, units in arguments.rise}
    named = {name for name, _, _ in arguments.font}
    if set(only) - named:
        raise SystemExit(f"--only {', '.join(sorted(set(only) - named))}: no such --font")
    fonts = fonts_of(arguments.font, style_of(arguments.face), replaces, only, centered, rises)
    lines = borrow(face, office, fonts)
    os.makedirs(arguments.out, exist_ok=True)
    target = os.path.join(arguments.out, os.path.basename(arguments.face))
    face.save(target)
    with open(target + ".borrowed.tsv", "w") as file:
        file.write("".join(line + "\n" for line in lines))
    counts = Counter(line.split("\t")[2] for line in lines)
    print(
        f"{os.path.basename(target)}: "
        + ", ".join(f"{count} from {name}" for name, count in counts.items())
    )


if __name__ == "__main__":
    main()
