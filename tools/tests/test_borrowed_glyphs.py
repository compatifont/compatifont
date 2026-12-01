from pathlib import Path
from typing import Any

import pytest
from faces import cff_face, face
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

import borrowed_glyphs

FACTORS = "0.5,0.6,0.7,0.8"


def fonts(tmp_path: Path) -> tuple[str, str, str]:
    """A face that lacks U+0301 and U+0400, its Office face, and two fonts to borrow from."""
    draft = face(
        tmp_path / "Draft-Bold.ttf",
        2048,
        {0x41: (0, 900, 0, 1400), 0x301: None, 0x400: None, 0x20: None},
    )
    office = face(
        tmp_path / "office.ttf",
        2048,
        {
            0x41: (0, 900, 0, 1400),
            0x301: (0, 300, 1500, 1700),
            0x400: (0, 900, 0, 1400),
            0x20: None,
        },
    )
    face(tmp_path / "Marks-Bold.ttf", 2000, {0x301: (100, 300, 1400, 1600), 0x400: None})
    face(tmp_path / "Letters-Bold.ttf", 1000, {0x301: (0, 10, 0, 10), 0x400: (50, 550, 0, 700)})
    return draft, office, str(tmp_path)


def test_scales_each_font_by_its_factor_and_moves_it_to_the_office_side(
    tmp_path: Path, capsys: Any
) -> None:
    draft, office, folder = fonts(tmp_path)
    borrowed_glyphs.main(
        [
            str(tmp_path / "out"),
            office,
            draft,
            "--font",
            "Marks",
            f"{folder}/Marks-{{}}.ttf",
            FACTORS,
            "--font",
            "Letters",
            f"{folder}/Letters-{{}}.ttf",
            "0.9,0.8,0.9,0.9",
        ]
    )
    assert capsys.readouterr().out == "Draft-Bold.ttf: 1 from Marks, 1 from Letters\n"
    listed = (tmp_path / "out" / "Draft-Bold.ttf.borrowed.tsv").read_text().splitlines()
    # 0.6 * 2048 / 2000 = 0.6144 and 0.8 * 2048 / 1000 = 1.6384, each point rounded.
    assert listed == [
        "u0301\t0301\tMarks\tu0301\t0.6\t-61",
        "u0400\t0400\tLetters\tu0400\t0.8\t-82",
    ]
    font: Any = TTFont(tmp_path / "out" / "Draft-Bold.ttf")
    mark = font["glyf"]["u0301"]
    assert (mark.xMin, mark.xMax, mark.yMin, mark.yMax) == (0, 123, 860, 983)
    letter = font["glyf"]["u0400"]
    assert (letter.xMin, letter.xMax, letter.yMin, letter.yMax) == (0, 819, 0, 1147)
    assert font["hmtx"]["u0400"] == (1024, 0)
    assert font["glyf"]["u0020"].numberOfContours == 0


def test_leaves_a_glyph_that_no_font_draws(tmp_path: Path, capsys: Any) -> None:
    draft, office, folder = fonts(tmp_path)
    borrowed_glyphs.main(
        [
            str(tmp_path / "out"),
            office,
            draft,
            "--font",
            "Marks",
            f"{folder}/Marks-{{}}.ttf",
            FACTORS,
        ]
    )
    assert capsys.readouterr().out == "Draft-Bold.ttf: 1 from Marks\n"
    font: Any = TTFont(tmp_path / "out" / "Draft-Bold.ttf")
    assert font["glyf"]["u0400"].numberOfContours == 0


def test_takes_nothing_from_a_font_without_a_face_of_the_style(tmp_path: Path, capsys: Any) -> None:
    draft, office, folder = fonts(tmp_path)
    borrowed_glyphs.main(
        [
            str(tmp_path / "out"),
            office,
            draft,
            "--font",
            "Upright",
            f"{folder}/Missing-{{}}.ttf",
            "0.5,none,0.5,none",
            "--font",
            "Letters",
            f"{folder}/Letters-{{}}.ttf",
            "0.9,0.8,0.9,0.9",
        ]
    )
    # The missing file of the Bold is never opened, and Letters gives both glyphs.
    assert capsys.readouterr().out == "Draft-Bold.ttf: 2 from Letters\n"


def test_needs_a_factor_for_each_style(tmp_path: Path) -> None:
    draft, office, folder = fonts(tmp_path)
    with pytest.raises(SystemExit, match="Marks: 2 factors"):
        borrowed_glyphs.main(
            [
                str(tmp_path / "out"),
                office,
                draft,
                "--font",
                "Marks",
                f"{folder}/Marks-{{}}.ttf",
                "0.5,0.6",
            ]
        )


def test_takes_no_factor_for_a_style_without_a_face_but_needs_one_for_the_face(
    tmp_path: Path, capsys: Any
) -> None:
    draft, office, folder = fonts(tmp_path)
    pattern = f"{folder}/Marks-{{}}.ttf"
    borrowed_glyphs.main(
        [str(tmp_path / "out"), office, draft, "--font", "Marks", pattern, "0.5,0.6,0.7,-"]
    )
    assert capsys.readouterr().out.startswith("Draft-Bold.ttf: ")
    with pytest.raises(SystemExit, match="Marks: no factor for Bold"):
        borrowed_glyphs.main(
            [str(tmp_path / "again"), office, draft, "--font", "Marks", pattern, "0.5,-,0.7,0.8"]
        )


def test_draws_only_the_listed_characters_of_a_font_and_the_others_from_the_next(
    tmp_path: Path, capsys: Any
) -> None:
    draft, office, folder = fonts(tmp_path)
    face(tmp_path / "Both-Bold.ttf", 1000, {0x301: (0, 100, 600, 700), 0x400: (0, 500, 0, 700)})
    arguments = [str(tmp_path / "out"), office, draft, "--font", "Both", f"{folder}/Both-{{}}.ttf"]
    letters = ["--font", "Letters", f"{folder}/Letters-{{}}.ttf", "0.9,0.8,0.9,0.9"]
    borrowed_glyphs.main([*arguments, "1,1,1,1", *letters, "--only", "Both", "U+0400"])
    assert capsys.readouterr().out == "Draft-Bold.ttf: 1 from Letters, 1 from Both\n"
    listed = (tmp_path / "out" / "Draft-Bold.ttf.borrowed.tsv").read_text().splitlines()
    assert [line.split("\t")[2] for line in listed] == ["Letters", "Both"]
    with pytest.raises(SystemExit, match="--only Other: no such --font"):
        borrowed_glyphs.main([*arguments, "1,1,1,1", "--only", "Other", "U+0400"])


def test_needs_the_style_in_the_file_name(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="no style"):
        borrowed_glyphs.style_of(str(tmp_path / "Draft.ttf"))


def test_replaces_the_listed_characters_with_the_named_font_centered_on_the_office_ink(
    tmp_path: Path, capsys: Any
) -> None:
    draft, office, folder = fonts(tmp_path)
    face(tmp_path / "Signs-Bold.ttf", 1000, {0x41: (100, 300, 0, 500), 0x400: (0, 400, 0, 700)})
    borrowed_glyphs.main(
        [
            str(tmp_path / "out"),
            office,
            draft,
            "--font",
            "Letters",
            f"{folder}/Letters-{{}}.ttf",
            "0.9,0.8,0.9,0.9",
            "--font",
            "Signs",
            f"{folder}/Signs-{{}}.ttf",
            "1,1,1,1",
            "--replace",
            "Signs",
            "U+0041,U+0400",
        ]
    )
    assert capsys.readouterr().out == "Draft-Bold.ttf: 2 from Signs, 1 from Letters\n"
    listed = (tmp_path / "out" / "Draft-Bold.ttf.borrowed.tsv").read_text().splitlines()
    # A, which the draft draws, and U+0400, which Letters draws first, both from Signs at 2048 /
    # 1000 = 2.048: A's ink from 205 to 614 across, its center 409.5, moved 40 to the center of the
    # Office ink from 0 to 900, 450.
    assert listed == [
        "u0041\t0041\tSigns\tu0041\t1.0\t40",
        "u0301\t0301\tLetters\tu0301\t0.8\t0",
        "u0400\t0400\tSigns\tu0400\t1.0\t40",
    ]
    font: Any = TTFont(tmp_path / "out" / "Draft-Bold.ttf")
    letter = font["glyf"]["u0041"]
    assert (letter.xMin, letter.xMax, letter.yMin, letter.yMax) == (245, 654, 0, 1024)
    assert font["hmtx"]["u0041"] == (1024, 245)


def test_centers_the_listed_characters_up_or_down_on_the_office_ink(
    tmp_path: Path, capsys: Any
) -> None:
    draft, office, folder = fonts(tmp_path)
    face(tmp_path / "Signs-Bold.ttf", 1000, {0x41: (100, 300, 0, 500), 0x400: (0, 400, 0, 700)})
    borrowed_glyphs.main(
        [
            str(tmp_path / "out"),
            office,
            draft,
            "--font",
            "Signs",
            f"{folder}/Signs-{{}}.ttf",
            "1,1,1,1",
            "--replace",
            "Signs",
            "U+0041,U+0400",
            "--center",
            "Signs",
            "U+0041",
        ]
    )
    capsys.readouterr()
    listed = (tmp_path / "out" / "Draft-Bold.ttf.borrowed.tsv").read_text().splitlines()
    # A's ink at 2.048 from 0 to 1024 up, its middle 512, moved up 188 to the middle of the Office
    # ink from 0 to 1400, 700; U+0400, not listed for --center, stays at its height.
    assert listed[0] == "u0041\t0041\tSigns\tu0041\t1.0\t40\t188"
    assert listed[-1] == "u0400\t0400\tSigns\tu0400\t1.0\t40"
    font: Any = TTFont(tmp_path / "out" / "Draft-Bold.ttf")
    letter = font["glyf"]["u0041"]
    assert (letter.xMin, letter.xMax, letter.yMin, letter.yMax) == (245, 654, 188, 1212)


def test_draws_a_cff_fonts_curves_as_quadratic_curves(tmp_path: Path) -> None:
    font = TTFont(cff_face(tmp_path / "Curves-Regular.otf"))
    glyph: Any = borrowed_glyphs.scaled(font, "A", 2.048)
    pen = BoundsPen(None)
    glyph.draw(pen, None)
    assert pen.bounds is not None
    left, bottom, right, top = pen.bounds
    # The box from 10 to 410 across and up to 500, with a curve that peaks at 537.5, times 2.048;
    # the quadratic curves within one unit of the cubic one.
    assert (left, bottom, right) == (20, 0, 840)
    assert abs(top - 537.5 * 2.048) <= 1
    assert any(not flag & 1 for flag in glyph.flags)


def test_centers_a_curved_glyph_by_its_ink_and_not_by_its_points(tmp_path: Path) -> None:
    glyph: Any = borrowed_glyphs.scaled(TTFont(cff_face(tmp_path / "Curves-Regular.otf")), "A", 1)
    office = TTFont(face(tmp_path / "office.ttf", 1000, {0x41: (10, 410, 100, 637)}))
    # The ink runs from 0 up to the curve's peak, 537.5, its middle 268.75; the points reach 550.
    # The Office ink's middle is 368.5: a move of about 100 up, where the points would give 94.
    assert abs(borrowed_glyphs.risen(glyph, office, 0x41) - 100) <= 1


def test_parses_single_code_points_and_inclusive_ranges() -> None:
    found = borrowed_glyphs.listed([("Latin", "U+0041-U+0043,U+005A")])
    assert found == {"Latin": frozenset({0x41, 0x42, 0x43, 0x5A})}


def test_splits_a_shared_glyph_before_replacing_one_character(tmp_path: Path) -> None:
    draft_path = face(tmp_path / "Draft-Regular.ttf", 2048, {0x5C: (0, 600, 0, 1200)})
    draft: Any = TTFont(draft_path)
    for subtable in draft["cmap"].tables:
        if subtable.isUnicode():
            subtable.cmap[0xA5] = subtable.cmap[0x5C]
    draft.save(draft_path)
    office = face(
        tmp_path / "office.ttf",
        2048,
        {0x5C: (0, 600, 0, 1200), 0xA5: (0, 600, 0, 1200)},
    )
    face(
        tmp_path / "Latin-Regular.ttf",
        2048,
        {0x5C: (10, 410, 0, 1100), 0xA5: (20, 720, 0, 1300)},
    )
    borrowed_glyphs.main(
        [
            str(tmp_path / "out"),
            office,
            draft_path,
            "--font",
            "Latin",
            f"{tmp_path}/Latin-{{}}.ttf",
            "1.0,-,-,-",
            "--replace",
            "Latin",
            "U+005C,U+00A5",
        ]
    )
    built: Any = TTFont(tmp_path / "out" / "Draft-Regular.ttf")
    cmap = built.getBestCmap()
    assert cmap[0x5C] != cmap[0xA5]
    bs = built["glyf"][cmap[0x5C]]
    yen = built["glyf"][cmap[0xA5]]
    assert bs.xMax - bs.xMin == 400
    assert yen.xMax - yen.xMin == 700
