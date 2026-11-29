from collections.abc import Mapping
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from faces import Box, rectangle
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.otlLib.builder import buildMathTable
from fontTools.ttLib import TTFont

import math_table
import outline_check

EXTENDER = 1


def font(
    path: Path,
    em: int,
    characters: Mapping[int, Box | None],
    extra: Mapping[str, Box] | None = None,
    sides: Mapping[str, int] | None = None,
) -> TTFont:
    """A face with a rectangle or an empty glyph for each character and each extra glyph name;
    each glyph is half an em wide, its left side its box's left or the given one."""
    names = {code: f"u{code:04X}" for code in characters}
    boxes: dict[str, Box | None] = {names[code]: box for code, box in characters.items()}
    boxes.update(extra or {})
    builder = FontBuilder(em, isTTF=True)
    builder.setupGlyphOrder([".notdef", *boxes])
    builder.setupCharacterMap(names)
    builder.setupGlyf(
        {".notdef": rectangle(None).glyph()} | {n: rectangle(b).glyph() for n, b in boxes.items()}
    )
    left = {name: box[0] for name, box in boxes.items() if box is not None} | dict(sides or {})
    builder.setupHorizontalMetrics(
        {name: (em // 2, left.get(name, 0)) for name in [".notdef", *boxes]}
    )
    builder.setupHorizontalHeader(ascent=em, descent=0)
    builder.setupNameTable({"familyName": "Test", "styleName": "Regular"})
    builder.setupOS2()
    builder.setupPost()
    builder.save(path)
    return TTFont(path)


def office(tmp_path: Path) -> str:
    """The Office face: a parenthesis that grows taller with two variants and an assembly, a hat
    that grows wider with an assembly, a fraction slash that grows taller, an italic i with its
    values and script forms, and dotless forms."""
    found = font(
        tmp_path / "office.ttf",
        2048,
        {
            0x28: (100, 500, -400, 1400),
            0x69: (100, 300, 0, 1000),
            0x131: (100, 300, 0, 800),
            0x302: (0, 600, 1300, 1500),
            0x2044: (0, 400, 0, 1400),
            0x1D456: (100, 400, 0, 1000),
            0x1D457: (100, 400, -400, 1000),
        },
        {
            "p.v1": (100, 700, -700, 1700),
            "p.v2": (100, 900, -1000, 2000),
            "p.bot": (100, 500, -1000, 0),
            "p.ext": (100, 300, 0, 500),
            "p.top": (100, 500, 0, 1000),
            "h.v1": (0, 900, 1300, 1500),
            "i.s1": (150, 350, 0, 1000),
            "i.s2": (200, 400, 0, 1000),
            "hat.flac": (0, 600, 1300, 1400),
            "mi.dtls": (100, 400, 0, 800),
            "mj.dtls": (100, 400, -400, 800),
        },
    )
    buildMathTable(
        found,
        constants={"AxisHeight": 585, "ScriptPercentScaleDown": 70},
        italicsCorrections={"u0069": 50, "p.v1": 30},
        topAccentAttachments={"u0069": 150, "u0028": 300},
        extendedShapes={"p.v1", "u0028"},
        mathKerns={"u0069": {"TopRight": ([400], [10, 20])}},
        minConnectorOverlap=200,
        vertGlyphVariants={
            "u0028": [("u0028", 1800), ("p.v1", 2400), ("p.v2", 3000)],
            "u2044": [("u2044", 1400)],
        },
        horizGlyphVariants={"u0302": [("u0302", 600), ("h.v1", 900)]},
        vertGlyphAssembly={
            "u0028": (
                [
                    ("p.bot", 0, 0, 300, 1000),
                    ("p.ext", EXTENDER, 300, 300, 500),
                    ("p.top", 0, 300, 0, 1000),
                ],
                0,
            )
        },
        horizGlyphAssembly={"u0302": ([("u0302", 0, 0, 100, 600), ("h.v1", 0, 100, 0, 900)], 0)},
    )
    features = """languagesystem DFLT dflt;
languagesystem math dflt;
feature ssty { sub u0069 from [i.s1 i.s2]; } ssty;
feature flac { sub u0302 by hat.flac; } flac;
feature dtls { sub u0069 by u0131; sub u1D456 by mi.dtls; sub u1D457 by mj.dtls; } dtls;
"""
    addOpenTypeFeaturesFromString(found, features)
    found.save(tmp_path / "office.ttf")
    return str(tmp_path / "office.ttf")


def borrowed(tmp_path: Path) -> str:
    """The borrowed font: a parenthesis with three variants and an assembly of four parts, a hat
    with a wider variant and no assembly, and a dotless form of the italic i only."""
    found = font(
        tmp_path / "Borrowed-Regular.ttf",
        1000,
        {
            0x28: (50, 250, -200, 700),
            0x302: (0, 300, 650, 750),
            0x1D456: (50, 200, 0, 500),
            0x1D457: None,
        },
        {
            "b.v1": (50, 350, -300, 700),
            "b.v2": (50, 450, -500, 1000),
            "b.v3": (50, 550, -1000, 1900),
            "b.bot": (50, 250, -500, 0),
            "b.ext": (50, 150, 0, 250),
            "b.mid": (50, 250, 0, 300),
            "b.top": (50, 250, 0, 500),
            "bh.v1": (0, 450, 650, 750),
            "bmi.dtls": (50, 200, 0, 400),
        },
    )
    buildMathTable(
        found,
        constants={"AxisHeight": 250},
        vertGlyphVariants={
            "u0028": [("u0028", 900), ("b.v1", 1000), ("b.v2", 1500), ("b.v3", 2900)]
        },
        horizGlyphVariants={"u0302": [("u0302", 300), ("bh.v1", 450)]},
        vertGlyphAssembly={
            "u0028": (
                [
                    ("b.bot", 0, 0, 100, 500),
                    ("b.ext", EXTENDER, 100, 100, 250),
                    ("b.mid", 0, 100, 100, 300),
                    ("b.top", 0, 100, 0, 500),
                ],
                0,
            )
        },
    )
    addOpenTypeFeaturesFromString(
        found, "languagesystem DFLT dflt;\nfeature dtls { sub u1D456 by bmi.dtls; } dtls;\n"
    )
    found.save(tmp_path / "Borrowed-Regular.ttf")
    return str(tmp_path / "Borrowed-Regular.ttf")


def built(tmp_path: Path) -> tuple[Any, list[str]]:
    font(
        tmp_path / "Draft-Regular.ttf",
        2048,
        {
            0x28: (120, 480, -400, 1400),
            0x69: (90, 290, 0, 1000),
            0x131: (90, 290, 0, 800),
            0x302: (0, 600, 1300, 1500),
            0x2044: (0, 400, 0, 1400),
            0x1D456: (100, 400, 0, 1000),
            0x1D457: (100, 400, -400, 1000),
        },
    )
    math_table.main(
        [
            str(tmp_path / "out"),
            office(tmp_path),
            str(tmp_path / "Draft-Regular.ttf"),
            "--font",
            "Borrowed",
            borrowed(tmp_path),
            "0.5",
        ]
    )
    out = tmp_path / "out" / "Draft-Regular.ttf"
    lists = [
        (tmp_path / "out" / f"Draft-Regular.ttf.{end}.tsv").read_text()
        for end in ("math", "copies", "math-gaps", "assembled")
    ]
    return TTFont(out), lists


def test_takes_the_office_numbers_with_the_borrowed_variants_and_parts(
    tmp_path: Path, capsys: Any
) -> None:
    face, (listed, _, gaps, assembled) = built(tmp_path)
    assert capsys.readouterr().out == (
        "Draft-Regular.ttf: 10 from Borrowed, 3 copied forms, 1 assembled variants, 4 gaps\n"
    )
    table = face["MATH"].table
    assert table.MathConstants.AxisHeight.Value == 585
    assert table.MathConstants.ScriptPercentScaleDown == 70
    variants = table.MathVariants
    assert variants.MinConnectorOverlap == 200
    assert variants.VertGlyphCoverage.glyphs == ["u0028"]
    paren = variants.VertGlyphConstruction[0]
    assert [(r.VariantGlyph, r.AdvanceMeasurement) for r in paren.MathGlyphVariantRecord] == [
        ("u0028", 1800),
        ("u0028.v1", 2400),
        ("u0028.v2", 3000),
    ]
    # At 0.5 * 2048 / 1000 = 1.024 the borrowed variants stand 1024, 1536 and 2970 tall: b.v3
    # stands in for 3000, and none is within 15% of 2400, which the borrowed parts make: the
    # bottom, five extenders, the middle and the top, 2611.2 in all, at seven even overlaps of
    # 30.17, from -700 to 1700 as the Office variant, centered across on its ink at 400.
    assert assembled.splitlines() == [
        "u0028.v1\tu0028.v1.p@246,-188\tu0028.v1.p.2@246,-218\tu0028.v1.p.2@246,8"
        "\tu0028.v1.p.2@246,233\tu0028.v1.p.2@246,459\tu0028.v1.p.2@246,685"
        "\tu0028.v1.p.3@246,911\tu0028.v1.p.4@246,1188"
    ]
    glyph = face["glyf"]["u0028.v1"]
    glyph.recalcBounds(face["glyf"])
    assert (glyph.xMin, glyph.yMin, glyph.xMax, glyph.yMax) == (297, -700, 502, 1700)
    assert [(p.glyph, p.PartFlags, p.FullAdvance) for p in paren.GlyphAssembly.PartRecords] == [
        ("u0028.vp0", 0, 1000),
        ("u0028.vp1", EXTENDER, 500),
        ("u0028.vp2", 0, 1000),
    ]
    # Each new variant and part is centered on its Office glyph's ink; the parts of an assembled
    # variant stay at their own place and move with it.
    assert listed.splitlines() == [
        "u0028.v1.p\t-\tBorrowed\tb.bot\t0.5\t0",
        "u0028.v1.p.2\t-\tBorrowed\tb.ext\t0.5\t0",
        "u0028.v1.p.3\t-\tBorrowed\tb.mid\t0.5\t0",
        "u0028.v1.p.4\t-\tBorrowed\tb.top\t0.5\t0",
        "u0028.v2\t-\tBorrowed\tb.v3\t0.5\t193",
        "u0028.vp0\t-\tBorrowed\tb.bot\t0.5\t146",
        "u0028.vp1\t-\tBorrowed\tb.ext\t0.5\t98",
        "u0028.vp2\t-\tBorrowed\tb.top\t0.5\t146",
        "u0302.h1\t-\tBorrowed\tbh.v1\t0.5\t220",
        "u1D456.dtls1\t-\tBorrowed\tbmi.dtls\t0.5\t122",
    ]
    assert face["hmtx"].metrics["u0028.v1"] == (1024, 297)
    assert face["hmtx"].metrics["u0028.v1.p"] == (512, 51)
    assert variants.HorizGlyphCoverage.glyphs == ["u0302"]
    assert variants.HorizGlyphConstruction[0].GlyphAssembly is None
    # The borrowed hat's wider variant, 461 wide, is not within 15% of 900, and there are no parts.
    assert face["glyf"]["u0302.h1"].xMax - face["glyf"]["u0302.h1"].xMin == 461
    assert gaps.splitlines() == [
        "U+2044\tVert construction: the borrowed font or the face lacks it",
        "U+0302\tHoriz variant of 900: no borrowed glyph or parts of its size",
        "U+0302\tHoriz assembly: the borrowed font has no parts in its places",
        "U+1D457\tdtls: a form without a glyph of its own",
    ]


def test_keeps_the_glyph_values_of_the_glyphs_that_the_face_has(tmp_path: Path) -> None:
    face, _ = built(tmp_path)
    info = face["MATH"].table.MathGlyphInfo
    italics = info.MathItalicsCorrectionInfo
    assert italics.Coverage.glyphs == ["u0069", "u0028.v1"]
    assert [record.Value for record in italics.ItalicsCorrection] == [50, 30]
    assert info.MathTopAccentAttachment.TopAccentCoverage.glyphs == ["u0028", "u0069"]
    assert info.ExtendedShapeCoverage.glyphs == ["u0028", "u0028.v1"]
    kern = info.MathKernInfo.MathKernInfoRecords[0].TopRightMathKern
    assert [value.Value for value in kern.KernValue] == [10, 20]


def test_copies_the_script_forms_and_takes_the_borrowed_dotless_forms(tmp_path: Path) -> None:
    face, (listed, copies, _, _) = built(tmp_path)
    # The Office forms' left sides are 50 and 100 more than the i's.
    assert copies.splitlines() == [
        "u0069.ssty1\tu0069\t50",
        "u0069.ssty2\tu0069\t100",
        "u0302.flac1\tu0302\t0",
    ]
    assert face["glyf"]["u0069.ssty2"].components[0].x == 100
    assert face["hmtx"].metrics["u0069.ssty1"][0] == 1024
    assert "u1D456.dtls1\t-\tBorrowed\tbmi.dtls" in listed
    lookups = face["GSUB"].table.LookupList.Lookup
    alternates = [
        table.alternates
        for lookup in lookups
        for table in lookup.SubTable
        if hasattr(table, "alternates")
    ]
    assert alternates == [{"u0069": ["u0069.ssty1", "u0069.ssty2"]}]
    singles = [
        table.mapping
        for lookup in lookups
        for table in lookup.SubTable
        if hasattr(table, "mapping")
    ]
    assert {"u0069": "u0131", "u1D456": "u1D456.dtls1"} in singles
    scripts = [record.ScriptTag for record in face["GSUB"].table.ScriptList.ScriptRecord]
    assert scripts == ["DFLT", "math"]


def test_the_outline_check_passes_the_borrowed_glyphs_and_the_copies(
    tmp_path: Path, capsys: Any
) -> None:
    built(tmp_path)
    capsys.readouterr()
    out = tmp_path / "out"
    font(tmp_path / "base.ttf", 2048, {0x69: (90, 290, 0, 1000)})
    (tmp_path / "new.txt").write_text("u0028\nu0131\nu0302\nu2044\nu1D456\nu1D457\n")
    with pytest.raises(SystemExit, match="0"):
        outline_check.main(
            [
                str(out / "Draft-Regular.ttf"),
                str(tmp_path / "base.ttf"),
                "--borrowed",
                str(out / "Draft-Regular.ttf.math.tsv"),
                "--copies",
                str(out / "Draft-Regular.ttf.copies.tsv"),
                "--assembled",
                str(out / "Draft-Regular.ttf.assembled.tsv"),
                "--font",
                "Borrowed",
                str(tmp_path / "Borrowed-Regular.ttf"),
                "0.5",
                "--drawn-new",
                str(tmp_path / "new.txt"),
            ]
        )
    summary = capsys.readouterr().out
    assert "fails" not in summary
    assert "'a copy of a glyph passes': 3" in summary
    assert "'assembled from borrowed parts passes': 1" in summary


def test_refuses_a_face_with_a_gsub_of_its_own(tmp_path: Path) -> None:
    face = font(tmp_path / "Draft-Regular.ttf", 2048, {0x69: (90, 290, 0, 1000)})
    addOpenTypeFeaturesFromString(
        face, "languagesystem DFLT dflt;\nfeature liga { sub u0069 by u0069; } liga;\n"
    )
    face.save(tmp_path / "Draft-Regular.ttf")
    with pytest.raises(SystemExit, match="a GSUB of its own"):
        math_table.main(
            [
                str(tmp_path / "out"),
                office(tmp_path),
                str(tmp_path / "Draft-Regular.ttf"),
                "--font",
                "Borrowed",
                borrowed(tmp_path),
                "0.5",
            ]
        )


def test_reads_no_forms_from_a_font_without_gsub(tmp_path: Path) -> None:
    plain = font(tmp_path / "plain.ttf", 1000, {0x41: None})
    assert math_table.forms_of(plain, "ssty") == {}
    assert math_table.office_scripts(plain) == []
    assert math_table.substitutions(object()) == []
    assert math_table.feature_text(["DFLT"], {"ssty": []}) == ""


def test_matches_as_many_variants_as_are_near_and_then_the_nearest() -> None:
    # Both within 15%: b to 2400 (4% off) and a to 3000 (1% off), each once.
    slots = [(1, 2400.0, 500.0), (2, 3000.0, 500.0)]
    assert math_table.matching(slots, [("a", 2970, 500), ("b", 2500, 500)]) == {1: "b", 2: "a"}
    # One option for two slots goes to the slot that it is nearer: 1100, 4.5% off, not 1000.
    assert math_table.matching([(1, 1000, 0), (2, 1100, 0)], [("x", 1050, 0)]) == {2: "x"}
    assert math_table.matching([(1, 1000, 0)], [("far", 1200, 0)]) == {}
    # Of two options within 15% along, the one nearer across: 5% + 0% against 0% + 40%.
    options = [("narrow", 1000, 300), ("wide", 1050, 500)]
    assert math_table.matching([(1, 1000, 500)], options) == {1: "wide"}
    # The one within 25% across first, though its sum of shares, 7% + 24%, is the larger.
    options = [("near", 3000, 1270), ("fits", 2820, 1240)]
    assert math_table.matching([(1, 3040, 1000)], options) == {1: "fits"}


def test_lays_parts_without_extenders_once() -> None:
    first = {"FullAdvance": 100, "StartConnectorLength": 0, "EndConnectorLength": 40}
    then = {"FullAdvance": 100, "StartConnectorLength": 40, "EndConnectorLength": 0}
    parts = [SimpleNamespace(PartFlags=0, **first), SimpleNamespace(PartFlags=0, **then)]
    # Without an extender the parts cannot reach 500: they overlap by the least, 10.
    assert [at for _, at in math_table.laid(parts, 500, 10, 1.0)] == [0.0, 90.0]
    # At 150 they would overlap evenly by 50, but overlap at most by their connectors' 40.
    assert [at for _, at in math_table.laid(parts, 150, 10, 1.0)] == [0.0, 60.0]
    # The shortest assembly is 100 + 100 - 40.
    assert math_table.shortest(parts, 10, 1.0) == 160.0


def nary_font(tmp_path: Path, name: str, base: Box, variant: Box) -> str:
    """An n-ary font `name` of 2048 units per em with a parenthesis `base` and a variant."""
    path = tmp_path / f"{name}-Regular.ttf"
    found = font(path, 2048, {0x28: base}, {"n.v1": variant})
    sizes = [("u0028", base[3] - base[2]), ("n.v1", variant[3] - variant[2])]
    buildMathTable(found, constants={"AxisHeight": 585}, vertGlyphVariants={"u0028": sizes})
    found.save(path)
    return str(path)


def wide(tmp_path: Path) -> str:
    """An n-ary font whose variant at the Office display height, 660 wide, has a stroke 1.078 of
    the Office variant's (600 wide), and whose parenthesis has the Office one's size."""
    return nary_font(tmp_path, "Wide", (0, 400, -300, 1500), (0, 660, -600, 1800))


def close(tmp_path: Path) -> str:
    """An n-ary font whose variant has the Office variant's size and stroke."""
    return nary_font(tmp_path, "Close", (0, 400, -300, 1500), (0, 600, -500, 1900))


def with_nary(
    tmp_path: Path, fonts: list[tuple[str, str]], weight: str
) -> tuple[list[str], list[str], Any]:
    """The n-ary list, the gaps and the face of the fixture's face built again with the n-ary
    `fonts`, the parenthesis an n-ary operator whose display variant is the Office one 2400
    tall."""
    built(tmp_path)
    office_font: Any = TTFont(tmp_path / "office.ttf")
    office_font["MATH"].table.MathConstants.DisplayOperatorMinHeight = 2400
    office_font.save(tmp_path / "office.ttf")
    options = [item for name, path in fonts for item in ("--nary", name, path)]
    math_table.main(
        [
            str(tmp_path / "nary"),
            str(tmp_path / "office.ttf"),
            str(tmp_path / "Draft-Regular.ttf"),
            "--font",
            "Borrowed",
            str(tmp_path / "Borrowed-Regular.ttf"),
            "0.5",
            *options,
            "--weight",
            weight,
            "--operators",
            "U+0028",
        ]
    )
    out = tmp_path / "nary" / "Draft-Regular.ttf"
    lists = [Path(f"{out}.{end}.tsv").read_text().splitlines() for end in ("nary", "math-gaps")]
    return lists[0], lists[1], TTFont(out)


def test_draws_an_operator_from_the_first_font_within_the_stroke_limit_at_the_office_height(
    tmp_path: Path, capsys: Any
) -> None:
    listed, gaps, face = with_nary(
        tmp_path, [("Wide", wide(tmp_path)), ("Close", close(tmp_path))], "0.1"
    )
    # Both glyphs come from the first font within 10% of the stroke, the display variant though
    # the second is nearer; each at the factor that gives the Office height (1.0 here), moved
    # across onto the Office middle and down onto the Office bottom.
    assert listed == [
        "u0028\tU+0028\tWide\tu0028\t1.000000\t100\t-100",
        "u0028.v1\tU+0028\tWide\tn.v1\t1.000000\t70\t-100",
    ]
    assert not any("stroke" in line for line in gaps)
    glyph = face["glyf"]["u0028.v1"]
    assert (glyph.xMin, glyph.yMin, glyph.xMax, glyph.yMax) == (70, -700, 730, 1700)
    assert face["hmtx"]["u0028"] == (1024, 100)
    assert "2 from Wide" in capsys.readouterr().out
    font(tmp_path / "base.ttf", 2048, {0x69: (90, 290, 0, 1000)})
    (tmp_path / "new.txt").write_text("u0131\nu0302\nu2044\nu1D456\nu1D457\n")
    out = tmp_path / "nary"
    with pytest.raises(SystemExit, match="0"):
        outline_check.main(
            [
                str(out / "Draft-Regular.ttf"),
                str(tmp_path / "base.ttf"),
                "--borrowed",
                str(out / "Draft-Regular.ttf.math.tsv"),
                "--nary",
                str(out / "Draft-Regular.ttf.nary.tsv"),
                "--copies",
                str(out / "Draft-Regular.ttf.copies.tsv"),
                "--assembled",
                str(out / "Draft-Regular.ttf.assembled.tsv"),
                "--font",
                "Borrowed",
                str(tmp_path / "Borrowed-Regular.ttf"),
                "0.5",
                "--font",
                "Wide",
                str(tmp_path / "Wide-Regular.ttf"),
                "-",
                "--drawn-new",
                str(tmp_path / "new.txt"),
            ]
        )
    assert "'an n-ary glyph from Wide passes': 2" in capsys.readouterr().out


def test_takes_a_later_font_when_the_first_is_beyond_the_stroke_limit(tmp_path: Path) -> None:
    fonts = [("Wide", wide(tmp_path)), ("Close", close(tmp_path))]
    listed, _, _ = with_nary(tmp_path, fonts, "0.05")
    assert listed[1] == "u0028.v1\tU+0028\tClose\tn.v1\t1.000000\t100\t-200"


def test_takes_the_nearest_stroke_beyond_the_limit_as_a_gap(tmp_path: Path) -> None:
    listed, gaps, _ = with_nary(tmp_path, [("Wide", wide(tmp_path))], "0.05")
    assert listed[1].startswith("u0028.v1\tU+0028\tWide\tn.v1\t")
    assert "U+0028\tthe n-ary glyph for p.v1 beyond the stroke limit" in gaps


def test_scales_a_glyph_to_the_office_height_by_a_factor_of_its_own(tmp_path: Path) -> None:
    # The font's own parenthesis, 900 of its 1000 units tall (1843 of the face's 2048), takes the
    # factor 2400 / 1843 so that it is as tall as the Office variant; its variant, 0.52 as wide
    # at that height, is beyond 25% across.
    path = tmp_path / "Small-Regular.ttf"
    found = font(path, 1000, {0x28: (0, 200, -150, 750)}, {"n.v1": (0, 300, -1100, 1200)})
    buildMathTable(
        found,
        constants={"AxisHeight": 250},
        vertGlyphVariants={"u0028": [("u0028", 900), ("n.v1", 2300)]},
    )
    found.save(path)
    listed, _, face = with_nary(tmp_path, [("Small", str(path))], "1.0")
    assert listed[1].split("\t")[2:5] == ["Small", "u0028", f"{2400 / 1843:.6f}"]
    glyph = face["glyf"]["u0028.v1"]
    assert (glyph.yMin, glyph.yMax) == (-700, 1700)


def test_draws_non_assembled_radical_variants_at_exact_office_height(tmp_path: Path) -> None:
    # In the fixture, the parenthesis's borrowed assembly's shortest length is 1400 * 0.5 * 2.048
    # (~1434), which reaches both v1 (2400) and v2 (3000); without an assembly on the borrowed
    # font, every vertical variant of a `--radicals` character is weighed at exact Office height.
    built(tmp_path)
    borrowed_font: Any = TTFont(tmp_path / "Borrowed-Regular.ttf")
    borrowed_font["MATH"].table.MathVariants.VertGlyphConstruction[0].GlyphAssembly = None
    borrowed_font.save(tmp_path / "Borrowed-Regular.ttf")
    w = wide(tmp_path)
    math_table.main(
        [
            str(tmp_path / "rad"),
            str(tmp_path / "office.ttf"),
            str(tmp_path / "Draft-Regular.ttf"),
            "--font",
            "Borrowed",
            str(tmp_path / "Borrowed-Regular.ttf"),
            "0.5",
            "--nary",
            "Wide",
            w,
            "--weight",
            "0.5",
            "--radicals",
            "U+0028",
        ]
    )
    out = tmp_path / "rad" / "Draft-Regular.ttf"
    listed = Path(f"{out}.nary.tsv").read_text().splitlines()
    assert [line.split("\t")[0] for line in listed] == ["u0028", "u0028.v1", "u0028.v2"]
    face: Any = TTFont(out)
    for name, expected in (
        ("u0028", (-400, 1400)),
        ("u0028.v1", (-700, 1700)),
        ("u0028.v2", (-1000, 2000)),
    ):
        g = face["glyf"][name]
        assert abs(g.yMin - expected[0]) <= 1 and abs(g.yMax - expected[1]) <= 1
