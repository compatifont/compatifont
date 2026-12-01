"""Small faces for the tests, built with fontTools: each character a rectangle or empty."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._f_v_a_r import Axis
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables._g_v_a_r import TupleVariation
from fontTools.ttLib.tables.ttProgram import Program

# A rectangle from left to right and from bottom to top, in font units.
Box = tuple[int, int, int, int]


def rectangle(box: Box | None) -> TTGlyphPen:
    """A pen holding the rectangle `box` (left, right, bottom, top), or nothing for None."""
    pen = TTGlyphPen(None)
    if box is not None:
        left, right, bottom, top = box
        pen.moveTo((left, bottom))
        pen.lineTo((left, top))
        pen.lineTo((right, top))
        pen.lineTo((right, bottom))
        pen.closePath()
    return pen


def face(path: Path, em: int, characters: Mapping[int, Box | None]) -> str:
    """A face at `path` with `em` units per em that maps each code point of `characters` to a
    glyph of its own, the code point's rectangle or empty."""
    names = {code: f"u{code:04X}" for code in characters}
    order = [".notdef", *names.values()]
    builder = FontBuilder(em, isTTF=True)
    builder.setupGlyphOrder(order)
    builder.setupCharacterMap(names)
    glyphs = {".notdef": TTGlyphPen(None).glyph()}
    glyphs.update({names[code]: rectangle(box).glyph() for code, box in characters.items()})
    builder.setupGlyf(glyphs)
    sides = {names[code]: box[0] for code, box in characters.items() if box is not None}
    builder.setupHorizontalMetrics({name: (em // 2, sides.get(name, 0)) for name in order})
    builder.setupHorizontalHeader(ascent=em, descent=0)
    builder.setupNameTable({"familyName": "Test", "styleName": "Regular"})
    builder.setupOS2()
    builder.setupPost()
    builder.save(path)
    return str(path)


def with_one_point(path: Path | str, name: str) -> None:
    """The glyph `name` of the face at `path` as one contour of one point, which draws no ink."""
    font: Any = TTFont(path)
    glyph: Any = Glyph()
    glyph.numberOfContours, glyph.endPtsOfContours = 1, [0]
    glyph.coordinates, glyph.flags = GlyphCoordinates([(0, 0)]), bytearray([1])
    glyph.program = Program()
    glyph.program.fromBytecode(b"")
    font["glyf"][name] = glyph
    font.save(path)


def cff_face(path: Path) -> str:
    """A CFF face of 1000 units per em: an A whose side bearing, 2, is off its left edge, 10."""
    builder = FontBuilder(1000, isTTF=False)
    builder.setupGlyphOrder([".notdef", "A"])
    builder.setupCharacterMap({0x41: "A"})
    strings = {}
    for name, box in ((".notdef", None), ("A", (10, 0, 410, 500))):
        pen = T2CharStringPen(500, None)
        if box:
            x0, y0, x1, y1 = box
            pen.moveTo((x0, y0))
            pen.lineTo((x0, y1))
            pen.curveTo((x0 + 100, y1 + 50), (x1 - 100, y1 + 50), (x1, y1))
            pen.lineTo((x1, y0))
            pen.closePath()
        strings[name] = pen.getCharString()
    builder.setupCFF("Base-Regular", {"FullName": "Base Regular"}, strings, {})
    builder.setupHorizontalMetrics({".notdef": (500, 0), "A": (500, 2)})
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    builder.setupNameTable({"familyName": "Base", "styleName": "Regular"})
    builder.setupOS2()
    builder.setupPost()
    builder.save(str(path))
    return str(path)


def variable_face(path: Path, em: int = 1000, thin: int = 40, bold: int = 240) -> str:
    """A variable TrueType face with a `wght` axis (100..900) and a `wdth` axis (50..100), whose
    glyph `u0041` is a vertical bar growing in width from `thin` at wght=100 to `bold` at
    wght=900."""
    face(path, em, {0x41: (100, 100 + thin, 0, 700)})
    font: Any = TTFont(path)
    fvar: Any = newTable("fvar")
    wght: Any = Axis()
    wght.axisTag, wght.minValue, wght.defaultValue, wght.maxValue = "wght", 100.0, 100.0, 900.0
    wght.axisNameID = 256
    wdth: Any = Axis()
    wdth.axisTag, wdth.minValue, wdth.defaultValue, wdth.maxValue = "wdth", 50.0, 100.0, 100.0
    wdth.axisNameID = 257
    font["name"].setName("Weight", 256, 3, 1, 0x409)
    font["name"].setName("Width", 257, 3, 1, 0x409)
    fvar.axes, fvar.instances = [wght, wdth], []
    font["fvar"] = fvar
    delta = bold - thin
    gvar: Any = newTable("gvar")
    gvar.variations = {
        ".notdef": [],
        "u0041": [
            TupleVariation(
                {"wght": (0.0, 1.0, 1.0)},
                [(0, 0), (0, 0), (delta, 0), (delta, 0), None, None, None, None],
            ),
            TupleVariation(
                {"wdth": (-1.0, -1.0, 0.0)},
                [(0, 0), (0, 0), (-10, 0), (-10, 0), None, None, None, None],
            ),
        ],
    }
    font["gvar"] = gvar
    font.save(path)
    return str(path)
