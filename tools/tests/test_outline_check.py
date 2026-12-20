from pathlib import Path
from typing import Any

import pytest
from faces import Box, face, variable_face, with_one_point
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

import base_faces
import borrowed_glyphs
import letter_parts
import outline_check
import room_fit

EM = 2048
BASE: dict[int, Box | None] = {0x41: (100, 900, 0, 1400), 0x42: (100, 900, 0, 1400), 0x20: None}


def drawn_as(path: Path, name: str, rectangles: list[Box]) -> None:
    """The glyph `name` of the face at `path` redrawn as `rectangles`."""
    font: Any = TTFont(path)
    pen = TTGlyphPen(None)
    for left, right, bottom, top in rectangles:
        pen.moveTo((left, bottom))
        pen.lineTo((left, top))
        pen.lineTo((right, top))
        pen.lineTo((right, bottom))
        pen.closePath()
    font["glyf"][name] = pen.glyph()
    font.save(path)


def checked(arguments: list[str]) -> tuple[int, list[str]]:
    lines: list[str] = []
    with pytest.raises(SystemExit) as stop:
        outline_check.main(arguments, write=lines.append)
    return int(str(stop.value.code)), lines


def test_passes_a_move_across_and_fails_a_move_up(tmp_path: Path) -> None:
    base = face(tmp_path / "base.ttf", EM, BASE)
    draft = tmp_path / "draft.ttf"
    face(draft, EM, {**BASE, 0x43: (0, 10, 0, 10), 0x44: (0, 10, 0, 10)})
    drawn_as(draft, "u0041", [(150, 950, 0, 1400)])
    drawn_as(draft, "u0042", [(100, 900, 5, 1405)])
    (tmp_path / "new.txt").write_text("u0043\n")
    code, lines = checked([str(draft), base, "--drawn-new", str(tmp_path / "new.txt")])
    assert code == 1
    assert lines == [
        "{'drawn new fails': 1, 'drawn new passes': 1, 'empty passes': 2, "
        "'from the base fails': 1, 'from the base passes': 1} Arabic rise 0",
        "fails: u0042",
        "fails: u0044",
    ]


def test_slants_the_base_for_a_face_that_the_build_slants(tmp_path: Path) -> None:
    base = face(tmp_path / "base.ttf", EM, BASE)
    (tmp_path / "out").mkdir()
    slanted = str(tmp_path / "out" / "slanted.ttf")
    base_faces.slanted(base, slanted, 9)
    draft = tmp_path / "draft.ttf"
    face(draft, EM, BASE)
    font: Any = TTFont(slanted)
    moved: Any = TTFont(draft)
    for name in ("u0041", "u0042"):
        glyph = font["glyf"][name]
        glyph.coordinates.translate((30, 0))
        moved["glyf"][name] = glyph
    moved.save(draft)
    # A of the base at 9 degrees, moved across: 1400 units high, it leans 222 units right.
    assert list(moved["glyf"]["u0041"].coordinates)[1] == (352, 1400)
    assert checked([str(draft), base, "--slant", "9"]) == (
        0,
        ["{'empty passes': 2, 'from the base passes': 2} Arabic rise 0"],
    )
    code, lines = checked([str(draft), base, "--slant", "10"])
    assert (code, lines[1:]) == (1, ["fails: u0041", "fails: u0042"])
    assert checked([str(draft), base])[0] == 1


def test_extrapolates_the_base_for_an_extrapolated_draft(tmp_path: Path) -> None:
    var_base = variable_face(tmp_path / "var.ttf", em=2048, thin=100, bold=300)
    (tmp_path / "out").mkdir()
    spec = "wght:100:900:1.25:1.25:1.1:1.0"
    assert (
        base_faces.main(
            [
                str(tmp_path / "out"),
                str(tmp_path),
                "Draft",
                "--extrapolate",
                f"Regular={spec}",
                "Regular=var.ttf",
            ]
        )
        == 0
    )
    draft_path = tmp_path / "out" / "Draft-Regular.ttf"
    draft: Any = TTFont(draft_path)
    draft["glyf"]["u0041"].coordinates.translate((25, 0))
    draft.save(draft_path)
    assert checked([str(draft_path), var_base, "--extrapolate", spec])[0] == 0
    assert (
        checked([str(draft_path), var_base, "--extrapolate", "wght:100:900:1.5:1.5:1.1:1.0"])[0]
        == 1
    )


def test_passes_a_contour_of_one_point_that_the_base_has_too(tmp_path: Path) -> None:
    glyphs: dict[int, Box | None] = {**BASE, 0x43: None}
    base, draft = tmp_path / "base.ttf", tmp_path / "draft.ttf"
    for path in (base, draft):
        face(path, EM, glyphs)
        with_one_point(path, "u0043")
    code, lines = checked([str(draft), str(base)])
    assert code == 0
    assert lines == ["{'empty passes': 3, 'from the base passes': 2} Arabic rise 0"]


def test_needs_the_same_units_per_em(tmp_path: Path) -> None:
    base = face(tmp_path / "base.ttf", 1000, BASE)
    draft = face(tmp_path / "draft.ttf", EM, BASE)
    with pytest.raises(SystemExit, match="other units per em"):
        outline_check.main([draft, base])


def borrowed_draft(tmp_path: Path) -> tuple[str, str, str]:
    """A draft whose U+0301 `borrowed_glyphs.py` drew from a font at the factor 0.5."""
    base = face(tmp_path / "base.ttf", EM, BASE)
    face(tmp_path / "Draft-Regular.ttf", EM, {**BASE, 0x301: None})
    office = face(tmp_path / "office.ttf", EM, {**BASE, 0x301: (300, 500, 1500, 1700)})
    borrowed = face(tmp_path / "Marks-Regular.ttf", 1000, {0x301: (50, 250, 700, 900)})
    borrowed_glyphs.main(
        [
            str(tmp_path / "out"),
            office,
            str(tmp_path / "Draft-Regular.ttf"),
            "--font",
            "Marks",
            str(tmp_path / "Marks-{}.ttf"),
            "0.5,1,1,1",
        ]
    )
    return str(tmp_path / "out" / "Draft-Regular.ttf"), base, borrowed


def test_passes_a_borrowed_glyph_at_its_font_factor(tmp_path: Path) -> None:
    draft, base, borrowed = borrowed_draft(tmp_path)
    listed = draft + ".borrowed.tsv"
    assert Path(listed).read_text() == "u0301\t0301\tMarks\tu0301\t0.5\t249\n"
    code, lines = checked([draft, base, "--borrowed", listed, "--font", "Marks", borrowed, "0.5"])
    assert (code, lines) == (
        0,
        [
            "{'borrowed from Marks passes': 1, 'empty passes': 2, 'from the base passes': 2} "
            "Arabic rise 0"
        ],
    )


def test_fails_a_borrowed_glyph_at_another_factor_or_without_its_font(tmp_path: Path) -> None:
    draft, base, borrowed = borrowed_draft(tmp_path)
    listed = draft + ".borrowed.tsv"
    code, lines = checked([draft, base, "--borrowed", listed, "--font", "Marks", borrowed, "0.6"])
    assert (code, lines[1]) == (1, "fails: u0301")
    code, lines = checked([draft, base, "--borrowed", listed])
    assert (code, lines[0]) == (
        1,
        "{'borrowed from a font without --font fails': 1, "
        "'empty passes': 2, 'from the base passes': 2} Arabic rise 0",
    )


def test_passes_a_borrowed_glyph_emptied_later_only_when_no_character_maps_to_it(
    tmp_path: Path,
) -> None:
    draft, base, borrowed = borrowed_draft(tmp_path)
    listed = draft + ".borrowed.tsv"
    drawn_as(Path(draft), "u0301", [])
    arguments = [draft, base, "--borrowed", listed, "--font", "Marks", borrowed, "0.5"]
    code, lines = checked(arguments)
    assert (code, lines[1]) == (1, "fails: u0301")
    font: Any = TTFont(draft)
    for table in font["cmap"].tables:
        table.cmap.pop(0x301, None)
    font.save(draft)
    code, lines = checked(arguments)
    assert (code, lines) == (
        0,
        [
            "{'borrowed, then emptied passes': 1, 'empty passes': 2, 'from the base passes': 2} "
            "Arabic rise 0"
        ],
    )


def test_passes_a_borrowed_sign_moved_up_by_its_listed_amount_only(tmp_path: Path) -> None:
    base = face(tmp_path / "base.ttf", EM, BASE)
    face(tmp_path / "Draft-Regular.ttf", EM, {**BASE, 0x301: None})
    office = face(tmp_path / "office.ttf", EM, {**BASE, 0x301: (300, 500, 1500, 1700)})
    borrowed = face(tmp_path / "Marks-Regular.ttf", 1000, {0x301: (50, 250, 700, 900)})
    marks = str(tmp_path / "Marks-{}.ttf")
    out, draft = str(tmp_path / "out"), str(tmp_path / "Draft-Regular.ttf")
    options = ["--font", "Marks", marks, "0.5,1,1,1", "--center", "Marks", "U+0301"]
    borrowed_glyphs.main([out, office, draft, *options])
    listed = Path(out, "Draft-Regular.ttf.borrowed.tsv")
    # At 1.024 the mark's ink runs from 717 to 922 up, its middle 819.5, moved up 780 to 1600.
    assert listed.read_text() == "u0301\t0301\tMarks\tu0301\t0.5\t246\t780\n"
    arguments = [f"{out}/Draft-Regular.ttf", base, "--borrowed", str(listed)]
    code, lines = checked([*arguments, "--font", "Marks", borrowed, "0.5"])
    assert code == 0
    assert "'borrowed from Marks, moved up or down passes': 1" in lines[0]
    listed.write_text("u0301\t0301\tMarks\tu0301\t0.5\t246\t779\n")
    code, lines = checked([*arguments, "--font", "Marks", borrowed, "0.5"])
    assert (code, lines[1]) == (1, "fails: u0301")


def noto_lists(tmp_path: Path) -> list[str]:
    """Lists of an Arabic glyph from Noto with a stroke, a hamza moved up and a vowel mark moved
    down, all raised by the face's rise of 7."""
    (tmp_path / "outlines.tsv").write_text(
        "#rise\t7\n"
        "u0628\t1:0:0\t0\t5\t0:10:0:20\n"
        "u0623\t1:0:0;2:0:0\t0\t0\t-\n"
        "u064E\t2:0:0\t0\t0\t-\n"
    )
    (tmp_path / "hamza.tsv").write_text("u0623\t1\t30\n")
    (tmp_path / "marks.tsv").write_text("u064E\t-40\n")
    return [
        "--outlines",
        str(tmp_path / "outlines.tsv"),
        "--hamza",
        str(tmp_path / "hamza.tsv"),
        "--marks",
        str(tmp_path / "marks.tsv"),
    ]


def test_passes_the_glyphs_drawn_from_noto(tmp_path: Path) -> None:
    letters: dict[int, Box | None] = {0x628: (100, 900, 0, 500), 0x64E: (300, 500, 800, 900)}
    noto = face(tmp_path / "noto.ttf", EM, letters)
    base = face(tmp_path / "base.ttf", EM, BASE)
    draft = tmp_path / "draft.ttf"
    face(draft, EM, {**BASE, 0x628: None, 0x623: None, 0x64E: None, 0x5D0: None})
    drawn_as(draft, "u0628", [(105, 905, 7, 507), (0, 10, 7, 27)])
    drawn_as(draft, "u0623", [(100, 900, 7, 507), (300, 500, 837, 937)])
    drawn_as(draft, "u064E", [(300, 500, 767, 867)])
    code, lines = checked([str(draft), base, "--noto", noto, *noto_lists(tmp_path)])
    assert lines[0] == (
        "{'empty passes': 3, 'from Noto passes': 1, 'from Noto, hamza moved up passes': 1, "
        "'from Noto, vowel mark moved passes': 1, 'from the base passes': 2} Arabic rise 7"
    )
    assert code == 0


def test_fails_a_move_that_no_list_allows(tmp_path: Path) -> None:
    base = face(tmp_path / "base.ttf", EM, BASE)
    (tmp_path / "marks.tsv").write_text("u0041\t-40\n")
    noto = face(tmp_path / "noto.ttf", EM, {0x42: (100, 900, 0, 1400), 0x43: (0, 10, 0, 10)})
    draft = face(tmp_path / "draft.ttf", EM, {**BASE, 0x43: (5, 15, 0, 10)})
    code, lines = checked([draft, base, "--noto", noto, "--marks", str(tmp_path / "marks.tsv")])
    assert code == 1
    assert lines[0] == (
        "{\"Noto's by name passes\": 1, 'empty passes': 2, 'from the base passes': 1, "
        "'moved outside OUTLINES, or both a hamza and a vowel mark fails': 1} "
        "Arabic rise 0"
    )


def test_passes_a_base_glyph_cloned_for_a_distinct_office_advance(tmp_path: Path) -> None:
    base = face(tmp_path / "base.ttf", EM, {0x2D: (100, 500, 300, 380)})
    draft_path = tmp_path / "draft.ttf"
    face(draft_path, EM, {0x2D: (100, 500, 300, 380)})
    draft: Any = TTFont(draft_path)
    draft.setGlyphOrder([*draft.getGlyphOrder(), "u002D.u00AD"])
    draft["glyf"]["u002D.u00AD"] = draft["glyf"]["u002D"]
    draft["glyf"].glyphOrder = draft.getGlyphOrder()
    draft["hmtx"]["u002D.u00AD"] = (1400, 100)
    draft["maxp"].numGlyphs = len(draft.getGlyphOrder())
    draft["hhea"].numberOfHMetrics = len(draft.getGlyphOrder())
    draft.save(draft_path)
    code, lines = checked([str(draft_path), base])
    assert code == 0
    assert "'from the base passes': 2" in lines[0]


def composed_draft(tmp_path: Path) -> tuple[str, str, str]:
    """A draft whose U+FB00 `letter_parts.py` drew from two of its f, the base's f moved 50 units
    right, at an advance of 1900."""
    base = face(tmp_path / "base.ttf", EM, {0x66: (100, 400, 0, 1400)})
    path = face(tmp_path / "Draft-Regular.ttf", EM, {0x66: (150, 450, 0, 1400), 0xFB00: None})
    font: Any = TTFont(path)
    font["hmtx"].metrics["uFB00"] = (1900, 0)
    font.save(path)
    letter_parts.main([str(tmp_path / "out"), path, "--characters", "U+FB00"])
    draft = str(tmp_path / "out" / "Draft-Regular.ttf")
    return draft, base, draft + ".composed.tsv"


def test_passes_a_glyph_composed_of_the_base_letters_at_their_places(tmp_path: Path) -> None:
    draft, base, listed = composed_draft(tmp_path)
    assert Path(listed).read_text() == "uFB00\tFB00\tu0066@150\tu0066@1026\n"
    code, lines = checked([draft, base, "--composed", listed])
    assert (code, lines) == (
        0,
        [
            "{\"composed of the base's letters passes\": 1, 'empty passes': 1, "
            "'from the base passes': 1} Arabic rise 0"
        ],
    )
    # A part moved on its own fails, and so does a part that the base lacks.
    drawn_as(Path(draft), "uFB00", [(150, 450, 0, 1400), (1030, 1330, 0, 1400)])
    assert checked([draft, base, "--composed", listed])[1][1] == "fails: uFB00"
    Path(listed).write_text("uFB00\tFB00\tu0067@150\n")
    assert checked([draft, base, "--composed", listed])[1][1] == "fails: uFB00"


def test_passes_a_squeezed_glyph_only_at_its_listed_factor(tmp_path: Path) -> None:
    draft, base, listed = composed_draft(tmp_path)
    font: Any = TTFont(draft)
    assert room_fit.fit(font, "uFB00", (0, 588)) == (0.5, -150)
    font.save(draft)
    fitted = tmp_path / "fitted.tsv"
    fitted.write_text("uFB00\tFB00\t0.5\t-150\n")
    arguments = [draft, base, "--composed", listed, "--fitted", str(fitted)]
    assert checked(arguments)[0] == 0
    fitted.write_text("uFB00\tFB00\t0.6\t-150\n")
    assert checked(arguments)[1][1] == "fails: uFB00"
    (tmp_path / "borrowed").mkdir()
    borrowed, base, marks = borrowed_draft(tmp_path / "borrowed")
    font = TTFont(borrowed)
    # The mark's ink, 205 units wide from 300, squeezes to 100 units and moves into 0 to 100.
    assert room_fit.fit(font, "u0301", (0, 100)) == (0.4878, -300)
    font.save(borrowed)
    fitted.write_text("u0301\t0301\t0.4878\t-300\n")
    listed = borrowed + ".borrowed.tsv"
    arguments = [borrowed, base, "--borrowed", listed, "--font", "Marks", marks, "0.5"]
    assert checked([*arguments, "--fitted", str(fitted)])[0] == 0
    assert checked(arguments)[1][1] == "fails: u0301"
