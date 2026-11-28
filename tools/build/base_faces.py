"""base_faces.py OUT BASE FAMILY [--squeeze FACTOR] STYLE=FILE... [--slant DEGREES STYLE=UPRIGHT...]:
the faces of an open base in the form that the later steps of the build read, for a base whose
faces are not TrueType faces of 2048 units per em named FAMILY-STYLE.ttf, or whose outlines a
recipe squeezes across or slants. For each STYLE (Regular, Bold, Italic, BoldItalic), the file FILE
of the base folder BASE is written to OUT as FAMILY-STYLE.ttf:

- a face of another units per em takes 2048 in one change of units: every coordinate and value
  times 2048 over its units per em (fontTools' `scale_upem`), which keeps each outline's shape
  and its size in the em;
- a face with `CFF ` outlines takes TrueType outlines (`glyf`), each cubic curve drawn as
  quadratic curves within one unit of the 2048 (fontTools' `cu2qu`), with the outer contours
  turned clockwise as TrueType draws them, and each left side bearing the outline's left edge, as
  a CFF renderer places it (a TrueType renderer places the outline by the side bearing, which a
  CFF face may hold otherwise); the glyph names stay, stored as `post` format 2;
- a face without a `GDEF` table takes an empty one (version 1.2, an empty glyph class definition
  and no mark glyph sets), to which the later steps add the Office face's classes and their mark
  glyph sets;
- with --squeeze, every x coordinate of each outline, each component's x offset and each advance
  is FACTOR times its own, rounded to a unit, and each left side bearing is the outline's new left
  edge: the one squeeze of a font whose closed font is another closed font squeezed across, as
  Arial Narrow is Arial at 0.82 (the exception of `AGENTS.md`); nothing moves up or down. The
  slant goes with the outlines: `post.italicAngle` becomes the angle whose tangent is FACTOR times
  its own, and the run and offset of the caret FACTOR times their own. A component that is turned
  or slanted, or placed by its points rather than by an offset, would change its shape under the
  squeeze, and the step fails on it.

With --slant, for a base that lacks the italic styles of its Office font (AGENTS.md, the exception
for a base without italic styles), each STYLE is then written as the face of the style UPRIGHT
written above, slanted to the right by DEGREES: each glyph, components decomposed, with each point
(x, y) at (x + y tan DEGREES, y), rounded, and its left side bearing its new left edge, and the
face's angle as its own: `post.italicAngle` -DEGREES and the caret of `hhea` at DEGREES (a rise of
the units per em and a run of the rise times tan DEGREES, rounded); the advances and every other
value stay. `outline_check.py --slant` checks a draft against the upright base in the same way.

Prints each file with its units per em before and after, its count of converted glyphs and, with
--squeeze, the factor, and each slanted file with its upright file, the angle and its count of
glyphs.

`uv run -q --with fonttools python3 -I -B tools/build/base_faces.py OUT BASE FAMILY [--squeeze
FACTOR] STYLE=FILE... [--slant DEGREES STYLE=UPRIGHT...]`
"""

import math
import os
import sys
from collections.abc import Sequence
from typing import Any

from fontTools.misc.roundTools import otRound
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

UPEM = 2048
STYLES = ("Regular", "Bold", "Italic", "BoldItalic")
# The largest distance, in units of the 2048, between a cubic curve and its quadratic curves.
MAX_ERROR = 1.0


def truetype(font: Any) -> int:  # noqa: ANN401 - a fontTools face
    """Replaces the `CFF ` outlines of `font` with TrueType outlines; returns the glyphs."""
    order = font.getGlyphOrder()
    glyphs = font.getGlyphSet()
    glyf: Any = newTable("glyf")
    glyf.glyphOrder = order
    glyf.glyphs = {}
    hmtx = font["hmtx"].metrics
    for name in order:
        pen = TTGlyphPen(None)
        glyphs[name].draw(Cu2QuPen(pen, MAX_ERROR, reverse_direction=True))
        glyph = pen.glyph()
        glyph.recalcBounds(glyf)
        glyf.glyphs[name] = glyph
        hmtx[name] = (hmtx[name][0], glyph.xMin if glyph.numberOfContours else 0)
    font["glyf"] = glyf
    font["loca"] = newTable("loca")
    del font["CFF "]
    if "VORG" in font:
        del font["VORG"]
    font["head"].glyphDataFormat = 0
    post = font["post"]
    post.formatType = 2.0
    post.extraNames = []
    post.mapping = {}
    post.glyphOrder = order
    maxp: Any = newTable("maxp")
    maxp.tableVersion = 0x00010000
    for field in (
        "maxZones",
        "maxTwilightPoints",
        "maxStorage",
        "maxFunctionDefs",
        "maxInstructionDefs",
        "maxStackElements",
        "maxSizeOfInstructions",
        "maxComponentElements",
    ):
        setattr(maxp, field, 0)
    maxp.maxZones = 1
    font["maxp"] = maxp
    font.sfntVersion = "\x00\x01\x00\x00"
    return len(order)


def empty_gdef() -> Any:  # noqa: ANN401 - a fontTools table
    """A `GDEF` table of version 1.2 with nothing in it."""
    gdef: Any = otTables.GDEF()
    gdef.Version = 0x00010002
    for field in ("AttachList", "LigCaretList", "MarkAttachClassDef"):
        setattr(gdef, field, None)
    gdef.GlyphClassDef = otTables.GlyphClassDef()
    gdef.GlyphClassDef.classDefs = {}
    gdef.MarkGlyphSetsDef = otTables.MarkGlyphSetsDef()
    gdef.MarkGlyphSetsDef.MarkSetTableFormat = 1
    gdef.MarkGlyphSetsDef.Coverage = []
    table: Any = newTable("GDEF")
    table.table = gdef
    return table


def squeeze(font: Any, factor: float) -> None:  # noqa: ANN401 - a fontTools face
    """Every x coordinate of the outlines of `font`, each component's x offset and each advance
    times `factor`, rounded, with each left side bearing the outline's new left edge, and the
    slant of `post` and the caret of `hhea` squeezed with them."""
    glyf, hmtx = font["glyf"], font["hmtx"].metrics
    order = font.getGlyphOrder()
    for name in order:
        glyph = glyf[name]
        if glyph.isComposite():
            for component in glyph.components:
                turned = getattr(component, "transform", ((1, 0), (0, 1)))
                if turned[0][1] or turned[1][0] or not hasattr(component, "x"):
                    sys.exit(f"{name}: the component {component.glyphName} is turned or slanted")
                component.x = otRound(component.x * factor)
        elif glyph.numberOfContours > 0:
            glyph.coordinates = GlyphCoordinates(
                [(otRound(x * factor), y) for x, y in glyph.coordinates]
            )
    for name in order:
        glyph = glyf[name]
        glyph.recalcBounds(glyf)
        advance = otRound(hmtx[name][0] * factor)
        hmtx[name] = (advance, glyph.xMin if glyph.numberOfContours else 0)
    post, hhea = font["post"], font["hhea"]
    post.italicAngle = math.degrees(math.atan(factor * math.tan(math.radians(post.italicAngle))))
    hhea.caretSlopeRun = otRound(hhea.caretSlopeRun * factor)
    hhea.caretOffset = otRound(hhea.caretOffset * factor)


def prepared(path: str, out: str, factor: float | None = None) -> str:
    """The face at `path` written to `out` at 2048 units per em with TrueType outlines, with
    `factor` squeezed across; returns its line of the output."""
    font: Any = TTFont(path)
    units = font["head"].unitsPerEm
    if units != UPEM:
        scale_upem(font, UPEM)
    converted = truetype(font) if "CFF " in font else 0
    if "GDEF" not in font:
        font["GDEF"] = empty_gdef()
    if factor is not None:
        squeeze(font, factor)
    font.save(out)
    line = f"{os.path.basename(out)}\t{units} to {UPEM} units per em\t{converted} glyphs converted"
    return line if factor is None else f"{line}\tsqueezed to {factor} across"


def slant(degrees: float) -> tuple[float, float, float, float, float, float]:
    """The shear that slants an outline to the right by `degrees`, as an affine transform."""
    return (1, 0, math.tan(math.radians(degrees)), 1, 0, 0)


def slanted(path: str, out: str, degrees: float) -> str:
    """The face at `path` written to `out` with each glyph slanted to the right by `degrees`;
    returns its line of the output."""
    font: Any = TTFont(path)
    glyphs = font.getGlyphSet()
    drawn = {}
    for name in font.getGlyphOrder():
        recording = DecomposingRecordingPen(glyphs)
        glyphs[name].draw(recording)
        pen = TTGlyphPen(None)
        recording.replay(TransformPen(pen, slant(degrees)))
        drawn[name] = pen.glyph()
    glyf, hmtx = font["glyf"], font["hmtx"].metrics
    for name, glyph in drawn.items():
        glyph.recalcBounds(glyf)
        glyf[name] = glyph
        hmtx[name] = (hmtx[name][0], glyph.xMin if glyph.numberOfContours else 0)
    font["post"].italicAngle = -degrees
    hhea = font["hhea"]
    hhea.caretSlopeRise = font["head"].unitsPerEm
    hhea.caretSlopeRun = round(hhea.caretSlopeRise * slant(degrees)[2])
    font.save(out)
    upright, name = os.path.basename(path), os.path.basename(out)
    return f"{name}\t{upright} slanted by {degrees:g} degrees\t{len(drawn)} glyphs"


def write_slanted(out: str, family: str, written: set[str], arguments: Sequence[str]) -> None:
    """The styles of `--slant DEGREES STYLE=UPRIGHT...`, each from a style in `written`."""
    if len(arguments) < 2:
        sys.exit("--slant needs DEGREES and at least one STYLE=UPRIGHT")
    try:
        degrees = float(arguments[0])
    except ValueError:
        sys.exit(f"--slant {arguments[0]}: not a number of degrees")
    for pair in arguments[1:]:
        style, _, upright = pair.partition("=")
        if style not in STYLES or style in written or upright not in written:
            sys.exit(f"{pair}: not STYLE=UPRIGHT, UPRIGHT a style written above, STYLE another")
        face = os.path.join(out, f"{family}-{{}}.ttf")
        print(slanted(face.format(upright), face.format(style), degrees))
        written.add(style)


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    slants: list[str] | None = None
    if "--slant" in arguments:
        at = arguments.index("--slant")
        arguments, slants = arguments[:at], arguments[at + 1 :]
    if len(arguments) < 4:
        sys.exit(__doc__)
    out, base, family, pairs = arguments[0], arguments[1], arguments[2], arguments[3:]
    factor = None
    if pairs[0] == "--squeeze":
        if len(pairs) < 3:
            sys.exit(__doc__)
        factor, pairs = float(pairs[1]), pairs[2:]
    os.makedirs(out, exist_ok=True)
    written = set()
    for pair in pairs:
        style, _, name = pair.partition("=")
        if style not in STYLES or not name:
            sys.exit(f"{pair}: not STYLE=FILE with STYLE one of {', '.join(STYLES)}")
        path = os.path.join(out, f"{family}-{style}.ttf")
        print(prepared(os.path.join(base, name), path, factor))
        written.add(style)
    if slants is not None:
        write_slanted(out, family, written, slants)
    return 0


if __name__ == "__main__":
    sys.exit(main())
