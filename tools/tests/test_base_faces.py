from pathlib import Path
from typing import Any

import pytest
from faces import face
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont

import base_faces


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


def test_writes_a_cff_face_as_a_truetype_face_of_2048_units_per_em(tmp_path: Path) -> None:
    line = base_faces.prepared(cff_face(tmp_path / "base.otf"), str(tmp_path / "Base-Regular.ttf"))
    assert line == "Base-Regular.ttf\t1000 to 2048 units per em\t2 glyphs converted"
    font: Any = TTFont(tmp_path / "Base-Regular.ttf")
    assert font["head"].unitsPerEm == 2048
    assert "glyf" in font
    assert "CFF " not in font
    assert font.getGlyphOrder() == [".notdef", "A"]
    glyph = font["glyf"]["A"]
    assert (glyph.xMin, glyph.yMin, glyph.xMax) == (20, 0, 840)
    assert font["hmtx"]["A"] == (1024, 20)
    assert font["post"].formatType == 2.0
    assert font["GDEF"].table.MarkGlyphSetsDef.Coverage == []
    assert font["GDEF"].table.GlyphClassDef.classDefs == {}


def test_keeps_a_truetype_face_of_2048_units_per_em_and_its_gdef(tmp_path: Path) -> None:
    base = face(tmp_path / "base.ttf", 2048, {0x41: (0, 10, 0, 10)})
    line = base_faces.prepared(base, str(tmp_path / "Base-Regular.ttf"))
    assert line == "Base-Regular.ttf\t2048 to 2048 units per em\t0 glyphs converted"
    font: Any = TTFont(tmp_path / "Base-Regular.ttf")
    assert font["head"].unitsPerEm == 2048
    assert "GDEF" in font


def test_writes_each_style_under_the_family_name(tmp_path: Path, capsys: Any) -> None:
    (tmp_path / "base").mkdir()
    cff_face(tmp_path / "base" / "Base-It.otf")
    out = tmp_path / "out"
    assert base_faces.main([str(out), str(tmp_path / "base"), "Base", "Italic=Base-It.otf"]) == 0
    assert (out / "Base-Italic.ttf").exists()
    assert capsys.readouterr().out.startswith("Base-Italic.ttf\t1000 to 2048")


@pytest.mark.parametrize("pair", ["Oblique=Base-It.otf", "Italic=", "Italic"])
def test_refuses_a_pair_that_is_not_style_and_file(tmp_path: Path, pair: str) -> None:
    with pytest.raises(SystemExit):
        base_faces.main([str(tmp_path / "out"), str(tmp_path), "Base", pair])


def test_needs_a_pair() -> None:
    with pytest.raises(SystemExit):
        base_faces.main(["out", "base", "Base"])
