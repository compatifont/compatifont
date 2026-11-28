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

Writes the face to OUT under its file name and FACE.borrowed.tsv beside it, one line per glyph:
the glyph's name, its character, the font's name, the font's glyph, the factor and the move
across, which `outline_check.py --borrowed` checks. Prints per font the count of glyphs.

`uv run -q --with fonttools python3 -I -B borrowed_glyphs.py OUT OFFICE FACE --font Lato
FOLDER/Lato-{}.ttf 0.926,0.927,0.927,0.929 --font ...`
"""

import argparse
import itertools
import os
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

STYLES = ("Regular", "Bold", "Italic", "BoldItalic")


@dataclass(frozen=True)
class Borrowed:
    """A font that a face borrows glyphs from, at its one factor for the face's style."""

    name: str
    font: TTFont
    factor: float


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
    its origin, each point rounded to a whole unit."""
    glyph_set = font.getGlyphSet()
    recording = DecomposingRecordingPen(glyph_set)
    glyph_set[name].draw(recording)
    pen = TTGlyphPen(None)
    recording.replay(TransformPen(pen, (scale, 0, 0, scale, 0, 0)))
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


def wanted(face: TTFont, office: TTFont) -> dict[str, int]:
    """The face's empty glyphs whose Office glyph has an outline, each with its lowest character."""
    office_cmap = office.getBestCmap() or {}
    found: dict[str, int] = {}
    for code, name in sorted((face.getBestCmap() or {}).items()):
        other = office_cmap.get(code)
        if other is not None and not has_outline(face, name) and has_outline(office, other):
            found.setdefault(name, code)
    return found


def borrow(face: TTFont, office: TTFont, fonts: Sequence[Borrowed]) -> list[str]:
    """Gives each wanted glyph of `face` its borrowed outline; returns the lines of the list."""
    em = units_per_em(face)
    glyf: Any = face["glyf"]
    hmtx: Any = face["hmtx"]
    office_hmtx: Any = office["hmtx"]
    lines = []
    for name, code in wanted(face, office).items():
        source = next((font for font in fonts if has_ink(font.font, code)), None)
        if source is None:
            continue
        their = (source.font.getBestCmap() or {})[code]
        glyph = scaled(source.font, their, source.factor * em / units_per_em(source.font))
        glyph.recalcBounds(glyf)
        side = office_hmtx.metrics[(office.getBestCmap() or {})[code]][1]
        move = side - glyph.xMin
        glyph.coordinates.translate((move, 0))
        glyph.recalcBounds(glyf)
        glyf[name] = glyph
        hmtx.metrics[name] = (hmtx.metrics[name][0], side)
        lines.append(f"{name}\t{code:04X}\t{source.name}\t{their}\t{source.factor}\t{move}")
    return lines


def units_per_em(font: TTFont) -> int:
    head: Any = font["head"]
    return head.unitsPerEm


def has_ink(font: TTFont, code: int) -> bool:
    name = (font.getBestCmap() or {}).get(code)
    return name is not None and has_outline(font, name)


def fonts_of(options: Sequence[Sequence[str]], style: str) -> list[Borrowed]:
    """The borrowed fonts of the `--font` options for `style`."""
    found = []
    for name, pattern, factors in options:
        values = factors.split(",")
        if len(values) != len(STYLES):
            raise SystemExit(f"{name}: {len(values)} factors, not one for each of {STYLES}")
        value = values[STYLES.index(style)]
        if value == "-":
            raise SystemExit(f"{name}: no factor for {style}")
        if value != "none":
            found.append(Borrowed(name, TTFont(pattern.format(style)), float(value)))
    return found


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="borrowed_glyphs.py")
    parser.add_argument("out")
    parser.add_argument("office")
    parser.add_argument("face")
    parser.add_argument(
        "--font", nargs=3, action="append", default=[], metavar=("NAME", "PATTERN", "FACTORS")
    )
    arguments = parser.parse_args(argv)
    face, office = TTFont(arguments.face), TTFont(arguments.office)
    lines = borrow(face, office, fonts_of(arguments.font, style_of(arguments.face)))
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
