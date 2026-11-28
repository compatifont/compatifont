from pathlib import Path
from typing import Any

import pytest
from faces import face
from fontTools.ttLib import TTFont

import merged_face


def sources(tmp_path: Path, em: int = 1000) -> list[str]:
    """The `--font` options of two open fonts, the second with other units per em when `em` is
    not 1000: the first draws U+2190 and U+2713, the second U+2713, U+1F310 and U+03B1."""
    first = face(tmp_path / "First-Regular.ttf", 1000, {0x2190: (10, 400, 0, 600), 0x2713: None})
    second = face(
        tmp_path / "Second-Regular.ttf",
        em,
        {0x2713: (0, 300, 0, 300), 0x1F310: (20, 900, -100, 800), 0x3B1: (5, 50, 0, 50)},
    )
    font: Any = TTFont(second)
    font["name"].setName("Copyright The Second Company", 0, 3, 1, 0x409)
    font.save(second)
    first_license = tmp_path / "first.txt"
    first_license.write_text("Copyright The First Authors\n\nmore\n")
    second_license = tmp_path / "second.txt"
    second_license.write_text("Copyright The Second Authors\n")
    return [
        *("--font", "First", first, str(first_license)),
        *("--font", "Second", second, str(second_license)),
    ]


def characters(tmp_path: Path, codes: str) -> str:
    path = tmp_path / "characters.txt"
    path.write_text("# The characters.\n\n" + codes)
    return str(path)


def test_takes_each_character_from_the_first_font_that_maps_it(tmp_path: Path, capsys: Any) -> None:
    out = tmp_path / "out"
    listed = characters(tmp_path, "U+2190\nU+2713\nU+1F310\n")
    merged_face.main([str(out), "Symbols CF", "Regular", "1.00", listed, *sources(tmp_path)])
    assert capsys.readouterr().out == "SymbolsCF-Regular.ttf: 3 glyphs\n"
    assert (out / "SymbolsCF-Regular.ttf.added.tsv").read_text().splitlines() == [
        "u2190\t2190\tFirst\tu2190\t1.0\t0",
        "u2713\t2713\tFirst\tu2713\t1.0\t0",
        "u1F310\t1F310\tSecond\tu1F310\t1.0\t0",
    ]
    font: Any = TTFont(out / "SymbolsCF-Regular.ttf")
    assert font.getGlyphOrder() == [".notdef", "u2190", "u2713", "u1F310"]
    assert font.getBestCmap() == {0x2190: "u2190", 0x2713: "u2713", 0x1F310: "u1F310"}
    assert {table.format for table in font["cmap"].tables} == {4, 12}
    globe = font["glyf"]["u1F310"]
    assert (globe.xMin, globe.xMax, globe.yMin, globe.yMax) == (20, 900, -100, 800)
    assert font["hmtx"]["u1F310"] == (500, 20)
    names = font["name"]
    assert (names.getDebugName(1), names.getDebugName(2)) == ("Symbols CF", "Regular")
    assert (names.getDebugName(5), names.getDebugName(6)) == (
        "Version 1.00.1",
        "SymbolsCF-Regular",
    )
    assert names.getDebugName(0) == (
        "Copyright The First Authors; Copyright The Second Authors; Copyright The Second Company"
    )
    assert font["OS/2"].achVendID == "NONE"
    assert not {"GSUB", "GPOS", "fpgm", "prep", "cvt "} & set(font.keys())


def test_a_notice_that_a_license_and_a_name_table_share_is_given_once(tmp_path: Path) -> None:
    options = sources(tmp_path)
    Path(options[-1]).write_text("Copyright The Second Company\n")
    out = tmp_path / "out"
    listed = characters(tmp_path, "U+1F310\n")
    merged_face.main([str(out), "Symbols CF", "Regular", "1.00", listed, *options])
    font: Any = TTFont(out / "SymbolsCF-Regular.ttf")
    assert font["name"].getDebugName(0) == "Copyright The Second Company"


def test_a_font_that_gives_no_glyph_adds_no_notice(tmp_path: Path) -> None:
    out = tmp_path / "out"
    listed = characters(tmp_path, "U+2190\n")
    merged_face.main([str(out), "Symbols CF", "Regular", "1.00", listed, *sources(tmp_path)])
    font: Any = TTFont(out / "SymbolsCF-Regular.ttf")
    assert font["name"].getDebugName(0) == "Copyright The First Authors"


def test_refuses_a_missing_character_other_units_and_a_bad_list(tmp_path: Path) -> None:
    out = str(tmp_path / "out")
    missing = characters(tmp_path, "U+2190\nU+E000\n")
    with pytest.raises(SystemExit, match="U\\+E000: no font maps it"):
        merged_face.main([out, "Symbols CF", "Regular", "1.00", missing, *sources(tmp_path)])
    listed = characters(tmp_path, "U+2190\n")
    with pytest.raises(SystemExit, match="an outline is never scaled"):
        merged_face.main(
            [out, "Symbols CF", "Regular", "1.00", listed, *sources(tmp_path, em=2048)]
        )
    bad = characters(tmp_path, "2190\n")
    with pytest.raises(SystemExit, match="not a code point"):
        merged_face.main([out, "Symbols CF", "Regular", "1.00", bad, *sources(tmp_path)])


def test_a_name_that_two_fonts_use_gets_a_number() -> None:
    assert merged_face.free("u2713", {"u2713", "u2713.1"}) == "u2713.2"
    assert merged_face.free("u2756", {"u2713"}) == "u2756"
