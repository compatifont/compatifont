from pathlib import Path
from typing import Any

from faces import Box, face
from fontTools.ttLib import TTFont

import letter_parts

LETTERS: dict[int, Box | None] = {
    0x66: (100, 400, 0, 1400),
    0x49: (60, 200, 0, 1400),
    0x73: (50, 450, 0, 1000),
    0xFB00: None,
    0xFB06: None,
    0x2160: None,
    0x2161: None,
    0x41: None,
}


def draft(tmp_path: Path, advances: dict[str, int]) -> str:
    """A draft that draws f, I and s, with the glyphs of U+FB00 (f f), U+FB06 (s t), U+2160 (I),
    U+2161 (I I) and A empty, at `advances` where given."""
    path = face(tmp_path / "Draft-Regular.ttf", 2048, LETTERS)
    font: Any = TTFont(path)
    for name, advance in advances.items():
        font["hmtx"].metrics[name] = (advance, font["hmtx"].metrics[name][1])
    font.save(path)
    return path


def outline(font: Any, name: str) -> list[tuple[int, int]]:
    return list(font["glyf"][name].coordinates)


def test_sets_the_parts_side_by_side_with_each_joint_closed_to_the_advance(
    tmp_path: Path, capsys: Any
) -> None:
    path = draft(tmp_path, {"uFB00": 1900, "u2161": 600, "u0049": 400})
    letter_parts.main([str(tmp_path / "out"), path, "--characters", "U+FB00,U+2160-U+2161,U+0041"])
    assert capsys.readouterr().out == "Draft-Regular.ttf: 3 glyphs from the font's own letters\n"
    font: Any = TTFont(tmp_path / "out" / "Draft-Regular.ttf")
    # Two f of 1024 units close by 148 units at their one joint to fill 1900; the I of U+2160
    # keeps its place, and the two I of U+2161, 400 units each, close by 200 to fill 600.
    assert outline(font, "uFB00") == [
        (100, 0), (100, 1400), (400, 1400), (400, 0),
        (976, 0), (976, 1400), (1276, 1400), (1276, 0),
    ]  # fmt: skip
    assert outline(font, "u2160") == outline(font, "u0049")
    assert outline(font, "u2161") == [
        (60, 0), (60, 1400), (200, 1400), (200, 0),
        (260, 0), (260, 1400), (400, 1400), (400, 0),
    ]  # fmt: skip
    assert font["hmtx"]["uFB00"] == (1900, 100)
    assert font["hmtx"]["u2161"] == (600, 60)
    # A has no compatibility decomposition, and the s t of U+FB06 lacks its t.
    assert font["glyf"]["u0041"].numberOfContours == 0
    assert font["glyf"]["uFB06"].numberOfContours == 0
    listed = (tmp_path / "out" / "Draft-Regular.ttf.composed.tsv").read_text().splitlines()
    assert listed == [
        "u2160\t2160\tu0049@60",
        "u2161\t2161\tu0049@60\tu0049@260",
        "uFB00\tFB00\tu0066@100\tu0066@976",
    ]


def test_keeps_a_glyph_that_the_face_draws_already(tmp_path: Path) -> None:
    path = draft(tmp_path, {})
    font: Any = TTFont(path)
    font["glyf"]["uFB00"] = font["glyf"]["u0073"]
    font.save(path)
    letter_parts.main([str(tmp_path / "out"), path, "--characters", "U+FB00"])
    assert (tmp_path / "out" / "Draft-Regular.ttf.composed.tsv").read_text() == ""


def test_opens_the_joints_when_the_advance_is_wider_than_the_parts() -> None:
    assert letter_parts.places([500, 500, 500], 1600) == [0, 550, 1100]
    assert letter_parts.places([700], 900) == [0]


def test_draws_a_listed_glyph_again_from_its_letters_at_their_places(tmp_path: Path) -> None:
    path = draft(tmp_path, {"uFB00": 1900})
    letter_parts.main([str(tmp_path / "first"), path, "--characters", "U+FB00"])
    first = tmp_path / "first" / "Draft-Regular.ttf"
    # After the first drawing, the build moves the f 80 units right and the drawn glyph elsewhere,
    # each with its left side bearing.
    font: Any = TTFont(first)
    for name, move in (("u0066", 80), ("uFB00", -300)):
        glyph = font["glyf"][name]
        glyph.coordinates.translate((move, 0))
        glyph.recalcBounds(font["glyf"])
        font["hmtx"].metrics[name] = (font["hmtx"].metrics[name][0], glyph.xMin)
    font.save(first)
    letter_parts.main([str(tmp_path / "again"), str(first), "--again", f"{first}.composed.tsv"])
    font = TTFont(tmp_path / "again" / "Draft-Regular.ttf")
    assert outline(font, "uFB00") == [
        (180, 0), (180, 1400), (480, 1400), (480, 0),
        (1056, 0), (1056, 1400), (1356, 1400), (1356, 0),
    ]  # fmt: skip
    listed = (tmp_path / "again" / "Draft-Regular.ttf.composed.tsv").read_text()
    assert listed == "uFB00\tFB00\tu0066@180\tu0066@1056\n"
