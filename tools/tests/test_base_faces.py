from pathlib import Path
from typing import Any

import pytest
from faces import cff_face, face, variable_face
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

import base_faces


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


def composite_face(path: Path, transform: tuple[float, float, float, float]) -> str:
    """A TrueType face of 2048 units per em with the rectangle A (101 to 301 across, 0 to 700 up,
    advance 1001) and a composite B (advance 1024) of A at 51 across and 10 up, by `transform`."""
    face(path, 2048, {0x41: (101, 301, 0, 700), 0x42: None})
    font: Any = TTFont(path)
    pen = TTGlyphPen(font["glyf"])
    pen.addComponent("u0041", (*transform, 51, 10))
    font["glyf"]["u0042"] = pen.glyph()
    font["hmtx"]["u0041"] = (1001, 101)
    font.save(path)
    return str(path)


def test_squeezes_each_outline_offset_and_advance_across_and_nothing_up(tmp_path: Path) -> None:
    base = composite_face(tmp_path / "base.ttf", (1, 0, 0, 1))
    line = base_faces.prepared(base, str(tmp_path / "Base-Regular.ttf"), 0.82)
    assert line.endswith("\t0 glyphs converted\tsqueezed to 0.82 across")
    font: Any = TTFont(tmp_path / "Base-Regular.ttf")
    glyph, composite = font["glyf"]["u0041"], font["glyf"]["u0042"]
    # 101 * 0.82 = 82.82 and 301 * 0.82 = 246.82, each rounded; the heights stay.
    assert sorted(set(glyph.coordinates)) == [(83, 0), (83, 700), (247, 0), (247, 700)]
    assert (composite.components[0].x, composite.components[0].y) == (42, 10)
    assert font["hmtx"]["u0041"] == (821, 83)
    assert font["hmtx"]["u0042"] == (840, 125)


def test_squeezes_the_slant_and_the_caret_with_the_outlines(tmp_path: Path) -> None:
    base = composite_face(tmp_path / "base.ttf", (1, 0, 0, 1))
    italic: Any = TTFont(base)
    italic["post"].italicAngle = -12.0
    italic["hhea"].caretSlopeRise, italic["hhea"].caretSlopeRun = 2048, 435
    italic["hhea"].caretOffset = -11
    italic.save(base)
    base_faces.prepared(base, str(tmp_path / "Base-Italic.ttf"), 0.82)
    font: Any = TTFont(tmp_path / "Base-Italic.ttf")
    # atan(0.82 * tan(12 degrees)) = 9.887 degrees; 435 * 0.82 = 356.7 and -11 * 0.82 = -9.02.
    assert font["post"].italicAngle == pytest.approx(-9.887, abs=0.001)
    assert (font["hhea"].caretSlopeRise, font["hhea"].caretSlopeRun) == (2048, 357)
    assert font["hhea"].caretOffset == -9


def test_squeezes_a_flipped_component_and_refuses_a_slanted_one(tmp_path: Path) -> None:
    flipped = composite_face(tmp_path / "flipped.ttf", (-1, 0, 0, 1))
    base_faces.prepared(flipped, str(tmp_path / "Flipped-Regular.ttf"), 0.5)
    font: Any = TTFont(tmp_path / "Flipped-Regular.ttf")
    assert font["glyf"]["u0042"].components[0].x == 26
    slanted = composite_face(tmp_path / "slanted.ttf", (1, 0, 0.2, 1))
    with pytest.raises(SystemExit, match="u0041 is turned or slanted"):
        base_faces.prepared(slanted, str(tmp_path / "Slanted-Regular.ttf"), 0.5)


def test_keeps_the_glyph_of_an_unsqueezed_character_and_writes_out_a_composite_of_it(
    tmp_path: Path,
) -> None:
    base = composite_face(tmp_path / "base.ttf", (1, 0, 0, 1))
    line = base_faces.prepared(base, str(tmp_path / "Base-Regular.ttf"), 0.82, [0x41])
    assert line.endswith("\tsqueezed to 0.82 across, 1 characters kept")
    font: Any = TTFont(tmp_path / "Base-Regular.ttf")
    glyph, written = font["glyf"]["u0041"], font["glyf"]["u0042"]
    assert sorted(set(glyph.coordinates)) == [(101, 0), (101, 700), (301, 0), (301, 700)]
    assert font["hmtx"]["u0041"] == (1001, 101)
    # B is A at 51 across and 10 up, written out: (152, 10) to (352, 710), each x times 0.82.
    assert not written.isComposite()
    assert sorted(set(written.coordinates)) == [(125, 10), (125, 710), (289, 10), (289, 710)]
    assert font["hmtx"]["u0042"] == (840, 125)


def test_refuses_to_keep_a_character_that_the_base_lacks_or_draws_as_a_composite(
    tmp_path: Path,
) -> None:
    base = composite_face(tmp_path / "base.ttf", (1, 0, 0, 1))
    with pytest.raises(SystemExit, match="U\\+0043: kept unsqueezed, but the base does not map"):
        base_faces.prepared(base, str(tmp_path / "C-Regular.ttf"), 0.82, [0x43])
    with pytest.raises(SystemExit, match="its glyph u0042 is a composite"):
        base_faces.prepared(base, str(tmp_path / "B-Regular.ttf"), 0.82, [0x42])


def test_takes_the_unsqueezed_characters_after_the_squeeze(tmp_path: Path, capsys: Any) -> None:
    (tmp_path / "base").mkdir()
    composite_face(tmp_path / "base" / "Base-R.ttf", (1, 0, 0, 1))
    out, base = str(tmp_path / "out"), str(tmp_path / "base")
    squeeze = ["--squeeze", "0.82", "--unsqueezed", "Regular=U+0041"]
    styles = ["Regular=Base-R.ttf", "Bold=Base-R.ttf"]
    assert base_faces.main([out, base, "B", *squeeze, *styles]) == 0
    printed = capsys.readouterr().out.splitlines()
    assert printed[0].endswith("squeezed to 0.82 across, 1 characters kept")
    assert printed[1].endswith("squeezed to 0.82 across")
    with pytest.raises(SystemExit):
        base_faces.main([out, base, "B", *squeeze])
    for wrong in ("U+0041", "Other=U+0041", "Regular="):
        with pytest.raises(SystemExit, match="not STYLE=U"):
            base_faces.main([out, base, "B", "--squeeze", "0.82", "--unsqueezed", wrong, *styles])
    with pytest.raises(SystemExit, match="Regular: a style not written"):
        base_faces.main([out, base, "B", *squeeze, "Bold=Base-R.ttf"])
    twice = [*squeeze, "--unsqueezed", "Regular=U+0042"]
    with pytest.raises(SystemExit, match="for one style once"):
        base_faces.main([out, base, "B", *twice, *styles])


def test_takes_the_squeeze_before_the_styles(tmp_path: Path, capsys: Any) -> None:
    (tmp_path / "base").mkdir()
    composite_face(tmp_path / "base" / "Base-R.ttf", (1, 0, 0, 1))
    out = str(tmp_path / "out")
    assert (
        base_faces.main(
            [out, str(tmp_path / "base"), "B", "--squeeze", "0.82", "Regular=Base-R.ttf"]
        )
        == 0
    )
    assert capsys.readouterr().out.endswith("squeezed to 0.82 across\n")
    with pytest.raises(SystemExit):
        base_faces.main([out, str(tmp_path / "base"), "B", "--squeeze", "0.82"])


@pytest.mark.parametrize("pair", ["Oblique=Base-It.otf", "Italic=", "Italic"])
def test_refuses_a_pair_that_is_not_style_and_file(tmp_path: Path, pair: str) -> None:
    with pytest.raises(SystemExit):
        base_faces.main([str(tmp_path / "out"), str(tmp_path), "Base", pair])


def test_needs_a_pair() -> None:
    with pytest.raises(SystemExit):
        base_faces.main(["out", "base", "Base"])


def test_writes_the_italic_styles_as_the_upright_faces_slanted(tmp_path: Path, capsys: Any) -> None:
    (tmp_path / "base").mkdir()
    face(tmp_path / "base" / "up.ttf", 2048, {0x41: (100, 300, 0, 1000), 0x20: None})
    out = tmp_path / "out"
    pairs = ["Regular=up.ttf", "--slant", "45", "Italic=Regular", "BoldItalic=Regular"]
    assert base_faces.main([str(out), str(tmp_path / "base"), "Base", *pairs]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[1:] == [
        "Base-Italic.ttf\tBase-Regular.ttf slanted by 45 degrees\t3 glyphs",
        "Base-BoldItalic.ttf\tBase-Regular.ttf slanted by 45 degrees\t3 glyphs",
    ]
    font: Any = TTFont(out / "Base-Italic.ttf")
    glyph = font["glyf"]["u0041"]
    # Each point moves right by its height: the top edge from 100..300 to 1100..1300.
    assert list(glyph.coordinates) == [(100, 0), (1100, 1000), (1300, 1000), (300, 0)]
    assert font["hmtx"]["u0041"] == (1024, 100)
    assert font["hmtx"]["u0020"] == (1024, 0)
    # The face declares its slant: the angle, and a caret that leans as its glyphs do.
    assert font["post"].italicAngle == -45
    assert (font["hhea"].caretSlopeRise, font["hhea"].caretSlopeRun) == (2048, 2048)
    upright: Any = TTFont(out / "Base-Regular.ttf")
    assert list(upright["glyf"]["u0041"].coordinates)[1] == (100, 1000)


def test_slants_an_upright_style_in_place_after_the_others_took_it_upright(
    tmp_path: Path, capsys: Any
) -> None:
    (tmp_path / "base").mkdir()
    face(tmp_path / "base" / "up.ttf", 2048, {0x41: (100, 300, 0, 1000)})
    out = tmp_path / "out"
    pairs = ["Regular=up.ttf", "--slant", "45", "Regular=Regular", "Italic=Regular"]
    assert base_faces.main([str(out), str(tmp_path / "base"), "Base", *pairs]) == 0
    assert capsys.readouterr().out.splitlines()[1:] == [
        "Base-Italic.ttf\tBase-Regular.ttf slanted by 45 degrees\t2 glyphs",
        "Base-Regular.ttf\tBase-Regular.ttf slanted by 45 degrees\t2 glyphs",
    ]
    # Both faces lean once: the Italic took the Regular before the Regular was slanted.
    for style in ("Italic", "Regular"):
        font: Any = TTFont(out / f"Base-{style}.ttf")
        assert list(font["glyf"]["u0041"].coordinates)[1] == (1100, 1000)
        assert font["post"].italicAngle == -45


@pytest.mark.parametrize(
    "slant",
    [
        ["--slant"],
        ["--slant", "9"],
        ["--slant", "steep", "Italic=Regular"],
        ["--slant", "9", "Italic=Bold"],
        ["--slant", "9", "Regular=Regular", "Regular=Regular"],
        ["--slant", "9", "Italic=Regular", "Italic=Italic"],
        ["--slant", "9", "Oblique=Regular"],
    ],
)
def test_refuses_a_slant_without_an_angle_and_a_written_upright_style(
    tmp_path: Path, slant: list[str]
) -> None:
    (tmp_path / "base").mkdir()
    face(tmp_path / "base" / "up.ttf", 2048, {0x41: (100, 300, 0, 1000)})
    with pytest.raises(SystemExit):
        base_faces.main(
            [str(tmp_path / "out"), str(tmp_path / "base"), "B", "Regular=up.ttf", *slant]
        )


def test_instantiates_a_variable_face_at_requested_axes(tmp_path: Path, capsys: Any) -> None:
    (tmp_path / "base").mkdir()
    variable_face(tmp_path / "base" / "Var.ttf", em=1000, thin=40, bold=240)
    out = tmp_path / "out"
    args = [
        str(out),
        str(tmp_path / "base"),
        "Base",
        "--axes",
        "Regular=wght:500,wdth:100",
        "--axes",
        "Bold=wght:900",
        "Regular=Var.ttf",
        "Bold=Var.ttf",
    ]
    assert base_faces.main(args) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].endswith("\tinstantiated wdth=100,wght=500")
    assert lines[1].endswith("\tinstantiated wght=900")
    regular: Any = TTFont(out / "Base-Regular.ttf")
    bold: Any = TTFont(out / "Base-Bold.ttf")
    assert "fvar" not in regular
    assert regular["head"].unitsPerEm == 2048
    # At wght=500, width grows from 40 to 140 in 1000 upem -> xMax = 240 * 2.048 = 492.
    assert regular["glyf"]["u0041"].xMax == round(240 * 2.048)
    assert bold["glyf"]["u0041"].xMax == round(340 * 2.048)


def test_refuses_bad_axes_options_or_non_variable_base(tmp_path: Path) -> None:
    (tmp_path / "base").mkdir()
    face(tmp_path / "base" / "Static.ttf", 2048, {0x41: (0, 100, 0, 700)})
    variable_face(tmp_path / "base" / "Var.ttf")
    out, base = str(tmp_path / "out"), str(tmp_path / "base")
    with pytest.raises(SystemExit, match="not a variable font"):
        base_faces.main([out, base, "B", "--axes", "Regular=wght:400", "Regular=Static.ttf"])
    for bad in ("wght:400", "Oblique=wght:400", "Regular=", "Regular=wg:400", "Regular=wght:abc"):
        with pytest.raises(SystemExit, match="--axes"):
            base_faces.main([out, base, "B", "--axes", bad, "Regular=Var.ttf"])
    with pytest.raises(SystemExit, match="once"):
        base_faces.main(
            [
                out,
                base,
                "B",
                "--axes",
                "Regular=wght:400",
                "--axes",
                "Regular=wght:500",
                "Regular=Var.ttf",
            ]
        )
    with pytest.raises(SystemExit, match="Bold: a style not written"):
        base_faces.main([out, base, "B", "--axes", "Bold=wght:700", "Regular=Var.ttf"])
    with pytest.raises(SystemExit):
        base_faces.main([out, base, "B", "--unknown", "x", "Regular=Var.ttf"])


def test_extrapolates_a_variable_face_and_rejects_bad_flags(tmp_path: Path, capsys: Any) -> None:
    (tmp_path / "base").mkdir()
    variable_face(tmp_path / "base" / "Var.ttf", em=1000, thin=40, bold=240)
    out = tmp_path / "out"
    spec = "Regular=wght:100:900:1.25:1.25:1.1:1.0"
    assert (
        base_faces.main(
            [str(out), str(tmp_path / "base"), "Base", "--extrapolate", spec, "Regular=Var.ttf"]
        )
        == 0
    )
    line = capsys.readouterr().out.splitlines()[0]
    assert "\textrapolated wght:100:900:1.25:1.25:1.1:1 (0 guarded)" in line
    result: Any = TTFont(out / "Base-Regular.ttf")
    assert "fvar" not in result
    assert result["head"].unitsPerEm == 2048
    with pytest.raises(SystemExit, match="conflicts with --axes"):
        base_faces.main(
            [
                str(out),
                str(tmp_path / "base"),
                "Base",
                "--axes",
                "Regular=wght:500",
                "--extrapolate",
                spec,
                "Regular=Var.ttf",
            ]
        )
    with pytest.raises(SystemExit, match="--extrapolate"):
        base_faces.main(
            [
                str(out),
                str(tmp_path / "base"),
                "Base",
                "--extrapolate",
                "Oblique=wght:100:900:1:1:1:1",
                "Regular=Var.ttf",
            ]
        )
    with pytest.raises(SystemExit, match="Bold: a style not written"):
        base_faces.main(
            [
                str(out),
                str(tmp_path / "base"),
                "Base",
                "--extrapolate",
                "Bold=wght:100:900:1.2:1.2:1:1",
                "Regular=Var.ttf",
            ]
        )
