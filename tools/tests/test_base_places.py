from pathlib import Path
from typing import Any

import pytest
from faces import face
from fontTools.ttLib import TTFont

import base_places


def draft(tmp_path: Path) -> str:
    """A base face and a draft face of the Bold: the draft's A and B moved right of the base's,
    its mark at another advance than the base's, its letter Ж lacking in the base."""
    (tmp_path / "base").mkdir()
    face(
        tmp_path / "base" / "Base-Bold.ttf",
        2048,
        {0x41: (100, 900, 0, 1400), 0x42: (50, 950, 0, 1400), 0x301: (-400, -100, 1500, 1700)},
    )
    face(tmp_path / "base" / "Base-BoldItalic.ttf", 2048, {0x41: (0, 10, 0, 10), 0x42: None})
    path = face(
        tmp_path / "Draft-Bold.ttf",
        2048,
        {
            0x41: (300, 1100, 0, 1400),
            0x42: (50, 950, 0, 1400),
            0x301: (200, 500, 1500, 1700),
            0x416: (300, 900, 0, 1400),
        },
    )
    font: Any = TTFont(path)
    font["hmtx"]["u0301"] = (1229, 200)
    font.save(path)
    return path


def test_puts_each_glyph_of_the_base_advance_at_the_base_place(tmp_path: Path, capsys: Any) -> None:
    path = draft(tmp_path)
    base_places.main([str(tmp_path / "out"), str(tmp_path / "base"), path])
    assert capsys.readouterr().out == "Draft-Bold.ttf: 1 glyphs at their base's place\n"
    font: Any = TTFont(tmp_path / "out" / "Draft-Bold.ttf")
    letter = font["glyf"]["u0041"]
    assert (letter.xMin, letter.xMax, letter.yMin, letter.yMax) == (100, 900, 0, 1400)
    assert font["hmtx"]["u0041"] == (1024, 100)
    # The mark has another advance than the base's, and the base lacks Ж: both stay.
    assert font["glyf"]["u0301"].xMin == 200
    assert font["glyf"]["u0416"].xMin == 300


def test_needs_one_base_face_of_the_style(tmp_path: Path) -> None:
    path = draft(tmp_path)
    with pytest.raises(SystemExit, match="0 faces of the style Italic"):
        base_places.main(
            [str(tmp_path / "out"), str(tmp_path / "base"), path.replace("Bold", "Italic")]
        )


def test_puts_back_only_the_glyphs_that_cover_the_office_ink_better_there(
    tmp_path: Path, capsys: Any
) -> None:
    """The draft's A lies right of the Office A, which stands at the base's place, and goes back;
    the draft's B lies nearer the Office B than the base's B does, and stays."""
    (tmp_path / "base").mkdir()
    face(
        tmp_path / "base" / "Base-Bold.ttf",
        2048,
        {0x41: (100, 900, 0, 1400), 0x42: (50, 950, 0, 1400)},
    )
    office = face(
        tmp_path / "Office-Bold.ttf", 2048, {0x41: (100, 900, 0, 1400), 0x42: (300, 1200, 0, 1400)}
    )
    path = face(
        tmp_path / "Draft-Bold.ttf", 2048, {0x41: (300, 1100, 0, 1400), 0x42: (250, 1150, 0, 1400)}
    )
    base_places.main([str(tmp_path / "out"), str(tmp_path / "base"), path, "--office", office])
    assert capsys.readouterr().out == "Draft-Bold.ttf: 1 glyphs at their base's place\n"
    font: Any = TTFont(tmp_path / "out" / "Draft-Bold.ttf")
    assert font["glyf"]["u0041"].xMin == 100
    assert font["glyf"]["u0042"].xMin == 250


def test_needs_one_office_face_for_each_face(tmp_path: Path) -> None:
    path = draft(tmp_path)
    with pytest.raises(SystemExit, match="one Office face for each face"):
        base_places.main(
            [str(tmp_path / "out"), str(tmp_path / "base"), path, "--office", path, path]
        )


def test_balanced_preserves_base_asymmetry_and_centers_overhangs(
    tmp_path: Path, capsys: Any
) -> None:
    (tmp_path / "base").mkdir()
    # Base A: lsb=100, width=800, rsb=124 (adv=1024, asymmetry=-24)
    # Base B: lsb=100, width=900, rsb=24 (adv=1024)
    face(
        tmp_path / "base" / "Base-Regular.ttf",
        2048,
        {0x41: (100, 900, 0, 1400), 0x42: (100, 1000, 0, 1400)},
    )
    # Draft A has wider advance 1200 and was shoved right to xMin=350; Draft B overhangs adv 800.
    path = face(
        tmp_path / "Draft-Regular.ttf",
        2048,
        {0x41: (350, 1150, 0, 1400), 0x42: (150, 1050, 0, 1400)},
    )
    font: Any = TTFont(path)
    font["hmtx"]["u0041"] = (1200, 350)
    font["hmtx"]["u0042"] = (800, 150)
    font.save(path)
    base_places.main([str(tmp_path / "out"), str(tmp_path / "base"), path, "--balanced"])
    assert capsys.readouterr().out == "Draft-Regular.ttf: 2 glyphs at their base's place\n"
    out_font: Any = TTFont(tmp_path / "out" / "Draft-Regular.ttf")
    # A: new_sb=400, target=round(0.5*(400 + 100 - 124))=188
    assert out_font["glyf"]["u0041"].xMin == 188
    # B: new_sb=-100 -> centered at -50
    assert out_font["glyf"]["u0042"].xMin == -50
