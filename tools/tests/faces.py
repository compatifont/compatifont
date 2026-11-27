"""Small faces for the tests, built with fontTools: each character a rectangle or empty."""

from collections.abc import Mapping
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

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
