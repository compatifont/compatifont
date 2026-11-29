from pathlib import Path
from typing import Any

import pytest
from fontTools.ttLib import TTCollection, TTFont
from test_math_table import built, close, wide, with_nary

import math_ink


def check(tmp_path: Path, limit: str, office: str | None = None) -> tuple[list[str], int]:
    """The lines and the exit status of the check of the math table fixture's face at `limit`."""
    built(tmp_path)
    lines: list[str] = []
    with pytest.raises(SystemExit) as status:
        math_ink.main(
            [
                office or str(tmp_path / "office.ttf"),
                str(tmp_path / "out" / "Draft-Regular.ttf"),
                "--limit",
                limit,
                "--along",
                "0.15",
                "--font",
                "Borrowed",
                str(tmp_path / "Borrowed-Regular.ttf"),
                "0.5",
                "--signs",
                "U+0069",
            ],
            lines.append,
        )
    return lines, int(status.value.code or 0)


def test_passes_the_signs_and_slots_within_the_limits_and_names_the_gaps(tmp_path: Path) -> None:
    lines, status = check(tmp_path, "0.7")
    # The fraction slash is a math symbol in a coverage, and i is asked for. The face has no
    # construction of the fraction slash, whose base slot is its glyph; the assembled parenthesis
    # is as tall as its slot and 205 / 600 as wide, within 0.7; the borrowed font has no hat 900
    # wide nor parts.
    assert lines == [
        "slot U+0302 Horiz 1\talong 0.512\tacross 0.510\tgap",
        "signs: 2 pass, 0 fail, 0 gaps; largest off: width 0.000, height 0.000",
        "slots: 5 pass, 0 fail, 1 gaps; largest off: along 0.010, across 0.658",
    ]
    assert status == 0


def test_fails_a_sign_above_the_limit_that_the_borrowed_font_could_fill(tmp_path: Path) -> None:
    built(tmp_path)
    face: Any = TTFont(tmp_path / "out" / "Draft-Regular.ttf")
    face["glyf"]["u0302"] = face["glyf"]["u0028"]
    face.save(tmp_path / "out" / "Draft-Regular.ttf")
    lines: list[str] = []
    with pytest.raises(SystemExit, match="1"):
        math_ink.main(
            [
                str(tmp_path / "office.ttf"),
                str(tmp_path / "out" / "Draft-Regular.ttf"),
                "--limit",
                "0.5",
                "--along",
                "0.15",
                "--font",
                "Borrowed",
                str(tmp_path / "Borrowed-Regular.ttf"),
                "0.5",
                "--signs",
                "U+0302",
            ],
            lines.append,
        )
    # The hat drawn as the parenthesis; the borrowed hat at 0.5 is 0.512 of the Office hat both
    # ways, within 0.5.
    assert lines[0] == "sign U+0302\twidth 0.600\theight 9.000\tfails"
    assert lines[-2] == "signs: 1 pass, 1 fail, 0 gaps; largest off: width 0.400, height 8.000"
    # Its base slot, 0.6 as wide, is a gap: the borrowed hat is 0.512 as wide, beyond 0.15.
    assert "slot U+0302 Horiz 0\talong 0.600\tacross 9.000\tgap" in lines
    # The assembled parenthesis is 0.342 as wide, beyond 0.5; no borrowed variant is within 0.15
    # of its height, and the borrowed parts, which reach it, are as narrow: a gap.
    assert "slot U+0028 Vert 1\talong 1.000\tacross 0.342\tgap" in lines


def test_reads_the_office_face_of_a_collection(tmp_path: Path) -> None:
    built(tmp_path)
    collection: Any = TTCollection()
    collection.fonts = [TTFont(tmp_path / "Borrowed-Regular.ttf"), TTFont(tmp_path / "office.ttf")]
    collection.save(tmp_path / "office.ttc")
    lines, status = check(tmp_path, "0.7", f"{tmp_path / 'office.ttc'}#1")
    assert lines[-1].startswith("slots: 5 pass, 0 fail, 1 gaps")
    assert status == 0


def test_refuses_a_face_without_a_math_table(tmp_path: Path) -> None:
    built(tmp_path)
    face: Any = TTFont(tmp_path / "out" / "Draft-Regular.ttf")
    del face["MATH"]
    face.save(tmp_path / "plain.ttf")
    with pytest.raises(SystemExit, match="MATH table"):
        math_ink.main(
            [
                str(tmp_path / "office.ttf"),
                str(tmp_path / "plain.ttf"),
                "--limit",
                "0.5",
                "--along",
                "0.15",
                "--font",
                "Borrowed",
                str(tmp_path / "Borrowed-Regular.ttf"),
                "0.5",
            ]
        )


def test_checks_the_middles_of_the_signs_and_fails_one_that_the_build_could_move(
    tmp_path: Path,
) -> None:
    built(tmp_path)
    face: Any = TTFont(tmp_path / "out" / "Draft-Regular.ttf")
    for name, rise in (("u0302", 205), ("u0069", 100)):
        face["glyf"][name].coordinates.translate((0, rise))
    face.save(tmp_path / "out" / "Draft-Regular.ttf")
    lines: list[str] = []
    with pytest.raises(SystemExit, match="1"):
        math_ink.main(
            [
                str(tmp_path / "office.ttf"),
                str(tmp_path / "out" / "Draft-Regular.ttf"),
                "--limit",
                "0.7",
                "--along",
                "0.15",
                "--font",
                "Borrowed",
                str(tmp_path / "Borrowed-Regular.ttf"),
                "0.5",
                "--center",
                "0.01",
                "--signs",
                "U+0069,U+0302",
            ],
            lines.append,
        )
    # The hat, 205 units up of 2048, fails, as the borrowed font draws it; i, 100 up, is a gap.
    assert "middle U+0302\toff 0.100\tfails" in lines
    assert "middle U+0069\toff 0.049\tgap" in lines
    assert "middles: 1 pass, 1 fail, 1 gaps; largest off: off 0.100" in lines


def nary_check(
    tmp_path: Path, face: Path, fonts: list[tuple[str, str]], weight: str
) -> tuple[list[str], int]:
    """The n-ary lines and the exit status of the check of `face` with the n-ary `fonts`."""
    options = [item for name, path in fonts for item in ("--nary", name, path)]
    lines: list[str] = []
    with pytest.raises(SystemExit) as status:
        math_ink.main(
            [
                str(tmp_path / "office.ttf"),
                str(face),
                "--limit",
                "0.5",
                "--along",
                "0.15",
                "--font",
                "Borrowed",
                str(tmp_path / "Borrowed-Regular.ttf"),
                "0.5",
                *options,
                "--weight",
                weight,
                "--operators",
                "U+0028",
            ],
            lines.append,
        )
    return [line for line in lines if line.startswith("nary")], int(status.value.code or 0)


def test_checks_the_box_and_the_stroke_of_each_n_ary_glyph(tmp_path: Path) -> None:
    fonts = [("Wide", wide(tmp_path)), ("Close", close(tmp_path))]
    with_nary(tmp_path, fonts, "0.1")
    face = tmp_path / "nary" / "Draft-Regular.ttf"
    # Both glyphs sit on the Office boxes; the display variant's stroke is 0.078 off.
    lines, status = nary_check(tmp_path, face, fonts, "0.1")
    assert (lines, status) == (
        ["nary: 2 pass, 0 fail, 0 gaps; largest off: bottom 0.000, top 0.000, stroke 0.078"],
        0,
    )
    # Within 5% it fails, as the second font's variant would be within; without it, a gap.
    lines, status = nary_check(tmp_path, face, fonts, "0.05")
    assert "nary U+0028 1\tbottom 0.000\ttop 0.000\tstroke 0.078\tfails" in lines
    assert status == 1
    lines, status = nary_check(tmp_path, face, fonts[:1], "0.05")
    assert "nary U+0028 1\tbottom 0.000\ttop 0.000\tstroke 0.078\tgap" in lines
    assert status == 0


def test_checks_non_assembled_radical_variants_with_radicals_flag(tmp_path: Path) -> None:
    from test_math_table import test_draws_non_assembled_radical_variants_at_exact_office_height

    test_draws_non_assembled_radical_variants_at_exact_office_height(tmp_path)
    lines: list[str] = []
    with pytest.raises(SystemExit) as status:
        math_ink.main(
            [
                str(tmp_path / "office.ttf"),
                str(tmp_path / "rad" / "Draft-Regular.ttf"),
                "--limit",
                "0.5",
                "--along",
                "0.15",
                "--font",
                "Borrowed",
                str(tmp_path / "Borrowed-Regular.ttf"),
                "0.5",
                "--nary",
                "Wide",
                str(tmp_path / "Wide-Regular.ttf"),
                "--weight",
                "0.5",
                "--radicals",
                "U+0028",
                "--center",
                "0.01",
            ],
            lines.append,
        )
    assert status.value.code == 0
    assert any(line.startswith("nary: 3 pass, 0 fail, 0 gaps") for line in lines)


def test_fails_an_n_ary_glyph_off_the_office_box(tmp_path: Path) -> None:
    fonts = [("Wide", wide(tmp_path))]
    with_nary(tmp_path, fonts, "0.1")
    face: Any = TTFont(tmp_path / "nary" / "Draft-Regular.ttf")
    face["glyf"]["u0028.v1"].coordinates.translate((0, 2))
    face.save(tmp_path / "moved.ttf")
    lines, status = nary_check(tmp_path, tmp_path / "moved.ttf", fonts, "0.1")
    assert "nary U+0028 1\tbottom 2.000\ttop 2.000\tstroke 0.078\tfails" in lines
    assert status == 1
