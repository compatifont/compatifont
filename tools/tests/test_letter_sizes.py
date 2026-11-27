"""Tests of tools/letter_sizes.py on small faces built with fontTools."""

from pathlib import Path

import pytest
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

import letter_sizes


def box(left: int, right: int, top: int) -> TTGlyphPen:
    """A pen holding one rectangle from `left` to `right` and from the baseline to `top`."""
    pen = TTGlyphPen(None)
    pen.moveTo((left, 0))
    pen.lineTo((left, top))
    pen.lineTo((right, top))
    pen.lineTo((right, 0))
    pen.closePath()
    return pen


def face(path: Path, em: int, letters: dict[str, tuple[int, int, int]]) -> str:
    """A face at `path` whose letters are rectangles (left, right, top), and an empty space."""
    names = [".notdef", "space", *letters]
    builder = FontBuilder(em, isTTF=True)
    builder.setupGlyphOrder(names)
    builder.setupCharacterMap({ord(" "): "space", **{ord(n): n for n in letters}})
    glyphs = {".notdef": TTGlyphPen(None).glyph(), "space": TTGlyphPen(None).glyph()}
    glyphs.update({name: box(*shape).glyph() for name, shape in letters.items()})
    builder.setupGlyf(glyphs)
    builder.setupHorizontalMetrics({name: (em // 2, 0) for name in names})
    builder.setupHorizontalHeader(ascent=em, descent=0)
    builder.setupNameTable({"familyName": "Test", "styleName": "Regular"})
    builder.setupOS2()
    builder.setupPost()
    builder.save(path)
    return str(path)


def test_gives_each_size_in_an_em_of_2048_and_as_a_share_of_the_first_face(tmp_path, capsys):
    first = face(
        tmp_path / "a.ttf", 2048, {"H": (0, 900, 1300), "x": (0, 800, 950), "l": (0, 180, 1400)}
    )
    second = face(
        tmp_path / "b.ttf", 1000, {"H": (0, 500, 714), "x": (0, 400, 536), "l": (10, 108, 700)}
    )
    letter_sizes.main([first, second])
    assert capsys.readouterr().out.splitlines() == [
        "face\tcap\tx-height\tstem",
        "a.ttf\t1300 (100.0 %)\t950 (100.0 %)\t180 (100.0 %)",
        "b.ttf\t1462 (112.5 %)\t1098 (115.6 %)\t201 (111.5 %)",
    ]


def test_refuses_a_letter_without_ink(tmp_path):
    path = face(
        tmp_path / "a.ttf", 1000, {"H": (0, 500, 700), "x": (0, 400, 500), "l": (0, 100, 700)}
    )
    with pytest.raises(SystemExit, match="' ' has no ink"):
        letter_sizes.ink(letter_sizes.TTFont(path), " ")
