from pathlib import Path
from typing import Any

import pytest
from faces import face
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables.DefaultTable import DefaultTable

import plain_values

CHARACTERS = {0x41: (100, 900, 0, 1400), 0x42: (100, 800, 0, 1400)}


def with_tables(path: str, thresholds: dict[str, int], gasp: bool) -> str:
    """The face at `path` with an `LTSH` table of `thresholds` and, with `gasp`, a `gasp` table."""
    font: Any = TTFont(path)
    ltsh: Any = newTable("LTSH")
    ltsh.version = 0
    ltsh.yPels = {name: thresholds.get(name, 1) for name in font.getGlyphOrder()}
    font["LTSH"] = ltsh
    if gasp:
        table: Any = newTable("gasp")
        table.version, table.gaspRange = 1, {0xFFFF: 15}
        font["gasp"] = table
    font.save(path)
    return path


def office_and_draft(tmp_path: Path) -> tuple[Path, str]:
    office = tmp_path / "office"
    office.mkdir()
    with_tables(face(office / "office.ttf", 2048, CHARACTERS), {"u0041": 30, "u0042": 12}, True)
    draft = with_tables(face(tmp_path / "Draft-Regular.ttf", 2048, CHARACTERS), {}, False)
    return office, draft


def test_takes_the_office_gasp_and_ltsh_thresholds(tmp_path: Path) -> None:
    office, draft = office_and_draft(tmp_path)
    lines: list[str] = []
    plain_values.main([str(tmp_path / "out"), str(office), draft], lines.append)
    assert lines == ["Draft-Regular.ttf: gasp taken; 2 LTSH thresholds"]
    font: Any = TTFont(tmp_path / "out" / "Draft-Regular.ttf")
    assert font["gasp"].gaspRange == {0xFFFF: 15}
    assert font["LTSH"].yPels["u0041"] == 30
    assert font["LTSH"].yPels["u0042"] == 12


def test_refuses_a_face_with_gpos_and_a_face_without_an_office_face(tmp_path: Path) -> None:
    office, draft = office_and_draft(tmp_path)
    font: Any = TTFont(draft)
    table = DefaultTable("GPOS")
    table.data = b"\0\0"
    font["GPOS"] = table
    font.save(tmp_path / "gpos.ttf")
    with pytest.raises(SystemExit, match="a GPOS table"):
        plain_values.main([str(tmp_path / "out"), str(office), str(tmp_path / "gpos.ttf")])
    font["name"].setName("Other", 1, 3, 1, 0x409)
    del font["GPOS"]
    font.save(tmp_path / "other.ttf")
    with pytest.raises(SystemExit, match="no Office face"):
        plain_values.main([str(tmp_path / "out"), str(office), str(tmp_path / "other.ttf")])


def test_needs_its_arguments() -> None:
    with pytest.raises(SystemExit):
        plain_values.main(["out", "office"])
