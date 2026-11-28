from pathlib import Path
from typing import Any

import pytest
from faces import face
from fontTools.ttLib import TTFont, newTable

import added_glyphs


def fonts(tmp_path: Path, em: int = 2048) -> tuple[str, str]:
    """A draft face that maps U+0041 and an open font that also draws U+2713 and U+2756."""
    draft = face(tmp_path / "Draft-Italic.ttf", 2048, {0x41: (0, 900, 0, 1400), 0x20: None})
    face(
        tmp_path / "Symbols-Italic.ttf",
        em,
        {0x41: (10, 20, 0, 10), 0x2713: (100, 700, -20, 900), 0x2756: (30, 1000, 0, 1000)},
    )
    return draft, f"{tmp_path}/Symbols-{{}}.ttf"


def test_adds_each_character_that_the_face_lacks_unscaled(tmp_path: Path, capsys: Any) -> None:
    draft, pattern = fonts(tmp_path)
    out = tmp_path / "out"
    added_glyphs.main([str(out), draft, "--font", "Symbols", pattern, "U+2713,U+2756,U+0041"])
    assert capsys.readouterr().out == "Draft-Italic.ttf: 2 added\n"
    assert (out / "Draft-Italic.ttf.added.tsv").read_text().splitlines() == [
        "u2713\t2713\tSymbols\tu2713\t1.0\t0",
        "u2756\t2756\tSymbols\tu2756\t1.0\t0",
    ]
    font: Any = TTFont(out / "Draft-Italic.ttf")
    cmap = font.getBestCmap()
    assert (cmap[0x41], cmap[0x2713], cmap[0x2756]) == ("u0041", "u2713", "u2756")
    check = font["glyf"]["u2713"]
    assert (check.xMin, check.xMax, check.yMin, check.yMax) == (100, 700, -20, 900)
    assert font["hmtx"]["u2713"] == (1024, 100)
    # The face's own glyph of U+0041 stays.
    letter = font["glyf"]["u0041"]
    assert (letter.xMin, letter.xMax) == (0, 900)


def test_a_name_that_the_face_uses_gets_a_number(tmp_path: Path) -> None:
    draft = face(tmp_path / "Draft-Regular.ttf", 1000, {0x41: (0, 500, 0, 700)})
    face(tmp_path / "Other-Regular.ttf", 1000, {0x2713: (0, 400, 0, 600)})
    font: Any = TTFont(draft)
    font["glyf"].glyphs["u2713"] = font["glyf"]["u0041"]
    font.setGlyphOrder([*font.getGlyphOrder(), "u2713"])
    font["glyf"].setGlyphOrder(font.getGlyphOrder())
    font["hmtx"].metrics["u2713"] = (500, 0)
    assert added_glyphs.free_name(font, "u2713") == "u2713.1"
    assert added_glyphs.free_name(font, "u2756") == "u2756"


def test_gives_device_widths_and_linear_sizes(tmp_path: Path) -> None:
    draft, pattern = fonts(tmp_path)
    font: Any = TTFont(draft)
    hdmx: Any = newTable("hdmx")
    hdmx.hdmx = {12: {name: 6 for name in font.getGlyphOrder()}}
    font["hdmx"] = hdmx
    ltsh: Any = newTable("LTSH")
    ltsh.yPels = {name: 7 for name in font.getGlyphOrder()}
    font["LTSH"] = ltsh
    font.save(draft)
    out = tmp_path / "out"
    added_glyphs.main([str(out), draft, "--font", "Symbols", pattern, "U+2713"])
    added: Any = TTFont(out / "Draft-Italic.ttf")
    # 1024 units of 2048 at 12 pixels per em is 6 pixels.
    assert added["hdmx"].hdmx[12]["u2713"] == 6
    assert added["hdmx"].hdmx[12]["u0041"] == 6
    assert added["LTSH"].yPels["u2713"] == 1
    assert added["LTSH"].yPels["u0041"] == 7


def test_refuses_a_font_of_other_units_per_em(tmp_path: Path) -> None:
    draft, pattern = fonts(tmp_path, em=1000)
    with pytest.raises(SystemExit, match="1000 units per em, not the face's 2048"):
        added_glyphs.main([str(tmp_path / "out"), draft, "--font", "Symbols", pattern, "U+2713"])


def test_refuses_a_character_that_the_font_lacks(tmp_path: Path) -> None:
    draft, pattern = fonts(tmp_path)
    with pytest.raises(SystemExit, match="Symbols does not map U\\+27A2"):
        added_glyphs.main([str(tmp_path / "out"), draft, "--font", "Symbols", pattern, "U+27A2"])


def test_reads_code_points_in_the_unicode_form() -> None:
    assert added_glyphs.characters_of("U+2713,U+1F600") == [0x2713, 0x1F600]
    with pytest.raises(SystemExit, match="not a code point"):
        added_glyphs.characters_of("2713")
