"""Small faces for the tests, built with fontTools: each character a rectangle or empty."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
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
