from pathlib import Path
from typing import Any

from faces import Box, face
from fontTools.ttLib import TTFont

import room_fit

# The draft's glyphs: inside its room, past its right edge, wider than its room, without ink, and
# one whose Office glyph has no ink. Each advance is 1024.
DRAFT: dict[int, Box | None] = {
    0x41: (100, 900, 0, 1400),
    0x42: (300, 1200, 0, 1400),
    0x43: (-100, 1900, 0, 1400),
    0x44: None,
    0x45: (100, 900, 0, 1400),
}
# The Office glyphs: B's ink reaches 50 units past the advance, which widens its room.
OFFICE: dict[int, Box | None] = {
    0x41: (100, 900, 0, 1400),
    0x42: (100, 1074, 0, 1400),
    0x43: (100, 900, 0, 1400),
    0x44: (100, 900, 0, 1400),
    0x45: None,
}


def fitted(tmp_path: Path, lines: str) -> tuple[Any, list[str]]:
    draft = face(tmp_path / "Draft-Regular.ttf", 2048, DRAFT)
    office = face(tmp_path / "office.ttf", 2048, OFFICE)
    listed = tmp_path / "Draft-Regular.ttf.borrowed.tsv"
    listed.write_text(lines)
    room_fit.main([str(tmp_path / "out"), office, draft, "--list", str(listed)])
    out = tmp_path / "out" / "Draft-Regular.ttf"
    return TTFont(out), Path(f"{out}.fitted.tsv").read_text().splitlines()


def test_moves_a_glyph_into_its_room_and_squeezes_a_wider_one(tmp_path: Path, capsys: Any) -> None:
    rows = "".join(f"u{code:04X}\t{code:04X}\tFont\tg\t1\t0\n" for code in DRAFT)
    font, listed = fitted(tmp_path, rows)
    assert capsys.readouterr().out == "Draft-Regular.ttf: 1 moved, 1 squeezed\n"
    # B's room ends at 1074, 126 units left of its ink's right edge; C's ink, 2000 units wide,
    # squeezes to 1024 units by the factor 0.512 and then moves 100 units into its room.
    assert listed == ["u0042\t0042\t1\t-126", "u0043\t0043\t0.512\t100"]
    glyf: Any = font["glyf"]
    assert (glyf["u0041"].xMin, glyf["u0041"].xMax) == (100, 900)
    assert (glyf["u0042"].xMin, glyf["u0042"].xMax) == (174, 1074)
    assert (glyf["u0043"].xMin, glyf["u0043"].xMax) == (0, 1024)
    assert (glyf["u0045"].xMin, glyf["u0045"].xMax) == (100, 900)
    assert font["hmtx"]["u0042"] == (1024, 174)
    assert font["hmtx"]["u0043"] == (1024, 0)


def test_leaves_a_glyph_that_its_character_no_longer_maps(tmp_path: Path) -> None:
    _, listed = fitted(tmp_path, "u0042\t0041\tFont\tg\t1\t0\n\n")
    assert listed == []


def test_squeezes_each_x_toward_the_leftmost_point() -> None:
    assert room_fit.squeezed([(10, 0), (20, 5), (30, 0)], 0.5) == [(10, 0), (15, 5), (20, 0)]
