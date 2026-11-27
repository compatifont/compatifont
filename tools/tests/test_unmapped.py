from pathlib import Path

import pytest
from faces import face, with_one_point
from fontTools.ttLib import TTFont

import unmapped

INK = (100, 900, 0, 1400)
# The Office face draws A and B and leaves the space empty.
OFFICE = {0x41: INK, 0x42: INK, 0x20: None}
# The draft draws A only; C is a character that the Office face lacks.
DRAFT = {0x41: INK, 0x42: None, 0x20: None, 0x43: None}


def test_finds_the_empty_glyphs_where_the_office_glyph_has_ink(tmp_path: Path) -> None:
    draft = TTFont(face(tmp_path / "draft.ttf", 2048, DRAFT))
    office = TTFont(face(tmp_path / "office.ttf", 2048, OFFICE))
    assert unmapped.missing(draft, office) == {0x42}


def test_keeps_a_space_that_the_office_face_draws_with_a_contour_of_one_point(
    tmp_path: Path,
) -> None:
    office_path = face(tmp_path / "office.ttf", 2048, OFFICE)
    with_one_point(office_path, "u0020")
    draft = TTFont(face(tmp_path / "draft.ttf", 2048, DRAFT))
    assert unmapped.missing(draft, TTFont(office_path)) == {0x42}


def test_unmaps_them_in_every_subtable_and_keeps_the_glyphs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    office_dir, out = tmp_path / "office", tmp_path / "out"
    office_dir.mkdir()
    face(office_dir / "office.ttf", 2048, OFFICE)
    draft = face(tmp_path / "Draft-Regular.ttf", 2048, DRAFT)
    unmapped.main([str(out), str(office_dir), draft])
    result = TTFont(out / "Draft-Regular.ttf")
    assert all(0x42 not in table.cmap for table in result["cmap"].tables)
    assert set(result.getBestCmap() or {}) == {0x41, 0x20, 0x43}
    assert "u0042" in result.getGlyphOrder()
    assert capsys.readouterr().out == "Draft-Regular.ttf: 1 characters left unmapped\n"


def test_needs_the_office_face_of_the_family_and_style(tmp_path: Path) -> None:
    office_dir = tmp_path / "office"
    office_dir.mkdir()
    draft = face(tmp_path / "Draft-Regular.ttf", 2048, DRAFT)
    with pytest.raises(SystemExit, match="no Office face"):
        unmapped.main([str(tmp_path / "out"), str(office_dir), draft])


def test_needs_a_face() -> None:
    with pytest.raises(SystemExit):
        unmapped.main(["out", "office"])
