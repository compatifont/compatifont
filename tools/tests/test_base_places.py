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
