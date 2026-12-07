from pathlib import Path
from typing import Any

import pytest
from faces import face
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.DefaultTable import DefaultTable

import own_vdmx

LETTERS = {0x48: (100, 900, 0, 1400), 0x67: (100, 900, -400, 1000), 0x20: None}


def with_table(path: Path, heights: own_vdmx.Heights) -> str:
    """The face at `path` with a `VDMX` table of `heights`."""
    font: Any = TTFont(path)
    table: Any = DefaultTable("VDMX")
    table.data = own_vdmx.table_bytes(heights)
    font["VDMX"] = table
    font.save(path)
    return str(path)


def test_reads_back_the_heights_that_it_writes() -> None:
    heights = {1: (1, 0), 2: (2, -1), 255: (230, -60)}
    assert own_vdmx.ansi_group(own_vdmx.table_bytes(heights)) == heights
    other_set = bytearray(own_vdmx.table_bytes(heights))
    other_set[6] = 0
    assert own_vdmx.ansi_group(bytes(other_set)) == {}


def test_finds_the_first_face_of_each_family_and_style_with_or_without_vdmx(tmp_path: Path) -> None:
    first = face(tmp_path / "a.ttf", 2048, LETTERS)
    face(tmp_path / "b.ttf", 2048, LETTERS)
    (tmp_path / "c.ttc").write_text("not a collection")
    (tmp_path / "d.txt").write_text("not a font")
    found = own_vdmx.office_faces(str(tmp_path))
    assert list(found) == [("test", "regular")]
    assert found[("test", "regular")].path == first


def test_gives_a_face_its_own_heights_and_compares_them(tmp_path: Path, capsys: Any) -> None:
    draft = face(tmp_path / "draft.ttf", 2048, LETTERS)
    office = tmp_path / "office"
    office.mkdir()
    with_table(Path(face(office / "office.ttf", 2048, LETTERS)), {12: (8, -2), 13: (8, -2)})
    own_vdmx.main([str(tmp_path / "out"), "--office", str(office), draft])
    line = capsys.readouterr().out.strip()
    assert line == (
        "draft.ttf: 255 sizes; of the Office group's 2 sizes, both heights equal at 1, "
        "the top at 1, the bottom at 1"
    )
    heights = own_vdmx.ansi_group(TTFont(tmp_path / "out" / "draft.ttf").getTableData("VDMX"))
    assert heights[12] == (8, -2)
    assert heights[255] == (174, -50)


def test_says_when_the_office_face_lacks_vdmx_or_is_missing(tmp_path: Path) -> None:
    draft = face(tmp_path / "draft.ttf", 2048, LETTERS)
    office = tmp_path / "office"
    office.mkdir()
    assert own_vdmx.with_vdmx(draft, str(tmp_path), {}, False).endswith(
        "; no Office face of its family and style"
    )
    faces = {("test", "regular"): TTFont(face(office / "office.ttf", 2048, LETTERS))}
    assert own_vdmx.with_vdmx(draft, str(tmp_path), faces, False).endswith(
        "; no VDMX in the Office face"
    )
    with pytest.raises(SystemExit, match="no Office face with VDMX"):
        own_vdmx.with_vdmx(draft, str(tmp_path), faces, True)


def test_takes_the_office_heights(tmp_path: Path, capsys: Any) -> None:
    draft = face(tmp_path / "draft.ttf", 2048, LETTERS)
    office = tmp_path / "office"
    office.mkdir()
    with_table(Path(face(office / "office.ttf", 2048, LETTERS)), {12: (9, -3), 13: (8, -2)})
    own_vdmx.main([str(tmp_path / "out"), "--office", str(office), "--office-heights", draft])
    assert capsys.readouterr().out.startswith(
        "draft.ttf: 2 sizes; of the Office group's 2 sizes, both heights equal at 2"
    )
    # Also falls back to bCharSet = 0 (all glyphs) when the Office face has no bCharSet = 1 group.
    office_font: Any = TTFont(office / "office.ttf")
    raw = bytearray(office_font.getTableData("VDMX"))
    raw[6] = 0
    office_font["VDMX"].data = bytes(raw)
    office_font.save(office / "office.ttf")
    own_vdmx.main([str(tmp_path / "out2"), "--office", str(office), "--office-heights", draft])
    assert "draft.ttf: 2 sizes" in capsys.readouterr().out


def test_writes_the_office_faces_without_their_tables(tmp_path: Path, capsys: Any) -> None:
    office = tmp_path / "office"
    office.mkdir()
    with_table(Path(face(office / "office.ttf", 2048, LETTERS)), {12: (9, -3)})
    own_vdmx.main([str(tmp_path / "out"), "--office", str(office), "--without", "Test"])
    assert capsys.readouterr().out == "test regular: written without VDMX\n"
    assert "VDMX" not in TTFont(tmp_path / "out" / "test-regular-without-vdmx.ttf")
    own_vdmx.main([str(tmp_path / "out"), "--office", str(office), "--without", "Other"])
    assert capsys.readouterr().out == ""
