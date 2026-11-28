"""Tests of tools/slant_angle.py on small faces built with fontTools."""

from pathlib import Path
from typing import Any

import pytest
from faces import face

import base_faces
import slant_angle


def test_finds_the_angle_at_which_the_italic_face_is_the_upright_slanted(
    tmp_path: Path, capsys: Any
) -> None:
    # A tall and a short glyph, an empty one, and one that the italic face lacks.
    glyphs = {0x41: (100, 300, 0, 1000), 0x42: (100, 300, 0, 500), 0x20: None}
    upright = face(tmp_path / "upright.ttf", 2048, {**glyphs, 0x43: (0, 10, 0, 10)})
    face(tmp_path / "plain.ttf", 2048, glyphs)
    italic = str(tmp_path / "italic.ttf")
    base_faces.slanted(str(tmp_path / "plain.ttf"), italic, 45)
    slant_angle.main([upright, italic, "--from", "40", "--to", "50", "--step", "5"])
    assert capsys.readouterr().out.splitlines() == [
        "angle\tmedian\twithin 2\tcompared",
        "40\t120.7\t0\t2",
        "45\t0.0\t2\t2",
        "50\t143.8\t0\t2",
        "best\t45",
    ]


def test_needs_a_character_with_ink_in_both_faces(tmp_path: Path) -> None:
    upright = face(tmp_path / "upright.ttf", 2048, {0x41: (0, 10, 0, 10), 0x20: None})
    italic = face(tmp_path / "italic.ttf", 2048, {0x42: (0, 10, 0, 10), 0x20: None})
    with pytest.raises(SystemExit, match="no character"):
        slant_angle.main([upright, italic])
