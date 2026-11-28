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


def test_finds_the_angle_by_the_ink_that_the_slanted_upright_glyphs_leave_unshared(
    tmp_path: Path, capsys: Any
) -> None:
    # The italic face draws the upright face's tall rectangle slanted by 10 degrees: slanted by
    # 10 degrees, the upright glyph covers its ink, and by 0 or 20 degrees it leaves some bare.
    upright = face(tmp_path / "upright.ttf", 1000, {0x41: (100, 300, 0, 700), 0x20: None})
    italic = str(tmp_path / "italic.ttf")
    base_faces.slanted(upright, italic, 10)
    slant_angle.main([upright, italic, "--ink", "1", "--from", "0", "--to", "20", "--step", "10"])
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "angle\tunshared\tcompared"
    shares = {line.split("\t")[0]: float(line.split("\t")[1]) for line in lines[1:4]}
    assert shares["10"] == pytest.approx(0, abs=0.02)
    assert min(shares["0"], shares["20"]) > 0.2
    assert lines[4] == "best\t10"
    with pytest.raises(SystemExit, match="plain files"):
        slant_angle.main([f"{upright}#0", italic, "--ink", "1"])


def test_needs_a_character_with_ink_in_both_faces(tmp_path: Path) -> None:
    upright = face(tmp_path / "upright.ttf", 2048, {0x41: (0, 10, 0, 10), 0x20: None})
    italic = face(tmp_path / "italic.ttf", 2048, {0x42: (0, 10, 0, 10), 0x20: None})
    with pytest.raises(SystemExit, match="no character"):
        slant_angle.main([upright, italic])
