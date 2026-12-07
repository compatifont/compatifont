from pathlib import Path
from typing import Any

import pytest
from faces import face, rectangle
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._k_e_r_n import KernTable_format_0
from fontTools.ttLib.tables.DefaultTable import DefaultTable

import open_draft

STYLES = ("Regular", "Bold", "Italic", "BoldItalic")
CALIBRI = ("Calibri", "Calibri-Bold", "Calibri-Italic", "Calibri-BoldItalic")
ARIAL = ("ArialMT", "Arial-BoldMT", "Arial-ItalicMT", "Arial-BoldItalicMT")
NARROW = ("ArialNarrow", "ArialNarrow-Bold", "ArialNarrow-Italic", "ArialNarrow-BoldItalic")
COURIER = (
    "CourierNewPSMT",
    "CourierNewPS-BoldMT",
    "CourierNewPS-ItalicMT",
    "CourierNewPS-BoldItalicMT",
)


def built(
    path: Path,
    glyphs: dict[str, tuple[int, int]],
    postscript: str,
    version: str = "Version 1.00",
    em: int = 2048,
) -> FontBuilder:
    """A face whose glyph NAME maps (advance, code point) and is a box, or an accent composite of
    the first glyph for a name that starts with `acc`."""
    order = [".notdef", *glyphs]
    builder = FontBuilder(em, isTTF=True)
    builder.setupGlyphOrder(order)
    builder.setupCharacterMap({code: name for name, (_, code) in glyphs.items()})
    drawn = {".notdef": rectangle(None).glyph()}
    first = next(iter(glyphs))
    for name, (advance, _) in glyphs.items():
        pen = rectangle((10, advance - 10, 0, 700))
        if name.startswith("acc"):
            pen = TTGlyphPen(drawn)
            pen.addComponent(first, (1, 0, 0, 1, 0, 0))
        drawn[name] = pen.glyph()
    builder.setupGlyf(drawn)
    builder.setupHorizontalMetrics({name: (glyphs.get(name, (500, 0))[0], 0) for name in order})
    builder.setupHorizontalHeader(ascent=1800, descent=-400)
    builder.setupNameTable(
        {"familyName": "Test", "styleName": "Regular", "psName": postscript, "version": version}
    )
    builder.setupOS2(sxHeight=1000, sCapHeight=1400, usWinAscent=1900)
    builder.setupPost()
    builder.save(path)
    return builder


def with_kerning(path: Path, pairs: dict[tuple[str, str], int], features: str = "") -> None:
    font: Any = TTFont(path)
    kern: Any = newTable("kern")
    kern.version = 0
    subtable = KernTable_format_0()
    subtable.version, subtable.coverage, subtable.format = 0, 1, 0
    subtable.kernTable = dict(pairs)
    kern.kernTables = [subtable]
    font["kern"] = kern
    if features:
        addOpenTypeFeaturesFromString(font, features, tables=["GPOS"])
    font.save(path)


BASE_GLYPHS = {"A": (1200, 0x41), "V": (1100, 0x56), "space": (500, 0x20), "accA": (1200, 0xC1)}
OFFICE_GLYPHS = {
    "g1": (1300, 0x41),
    "g2": (1250, 0x56),
    "g3": (600, 0x20),
    "g4": (900, 0x5A),
    "g5": (1300, 0xC1),
    "g6": (700, 0x5D0),
}
GPOS = """languagesystem DFLT dflt;
languagesystem latn dflt;
languagesystem latn TRK;
languagesystem hebr dflt;
@left = [g1 g4];
@right = [g2 g6];
lookup pairs { pos g1 g2 -90; pos g4 g1 -20; pos g6 g6 -5; } pairs;
lookup classes useExtension { pos @left @right -30; } classes;
lookup hebrew { pos g6 g1 -7; } hebrew;
lookup marks { pos g3 10; } marks;
feature kern {
  script latn; lookup pairs; lookup classes; language TRK;
  script hebr; lookup hebrew;
} kern;
feature cpsp { lookup marks; } cpsp;
"""


def faces(
    tmp_path: Path, base: str, names: tuple[str, ...], features: str = "", word: str = ""
) -> tuple[Path, Path]:
    """BASE-STYLE.ttf faces in tmp/base and Office faces of the PostScript `names` in tmp/office,
    one for each style of STYLES in order, the files named with `word` (else the first name)."""
    (tmp_path / "base").mkdir()
    (tmp_path / "office").mkdir()
    word = word or names[0].lower().removesuffix("mt")
    for style, postscript in zip(STYLES[: len(names)], names, strict=True):
        built(tmp_path / "base" / f"{base}-{style}.ttf", BASE_GLYPHS, f"{base}-{style}", em=1000)
        office = tmp_path / "office" / f"windows-{word}-{style.lower()}.ttf"
        built(office, OFFICE_GLYPHS, postscript, version="Version 7.06")
        with_kerning(office, {("g1", "g2"): -90, ("g4", "g1"): -20}, features)
    (tmp_path / "office" / "readme.txt").write_text("not a face")
    return tmp_path / "base", tmp_path / "office"


def kerned(font: TTFont) -> dict[str, list[tuple[str, ...]]]:
    """Each kern lookup's pairs or classes by the face's glyphs, by script/language."""
    gpos: Any = font["GPOS"].table
    found = {}
    for record in gpos.ScriptList.ScriptRecord:
        default = record.Script.DefaultLangSys
        for name, language in [("dflt", default)] + [
            (item.LangSysTag, item.LangSys) for item in record.Script.LangSysRecord
        ]:
            lookups = []
            for index in language.FeatureIndex:
                feature = gpos.FeatureList.FeatureRecord[index]
                assert feature.FeatureTag == "kern"
                for lookup in feature.Feature.LookupListIndex:
                    for subtable in gpos.LookupList.Lookup[lookup].SubTable:
                        table = getattr(subtable, "ExtSubTable", subtable)
                        if table.Format == 1:
                            lookups += [
                                (first, pair.SecondGlyph, str(pair.Value1.XAdvance))
                                for first, pairs in zip(
                                    table.Coverage.glyphs, table.PairSet, strict=True
                                )
                                for pair in pairs.PairValueRecord
                            ]
                        else:
                            lookups.append(
                                (*table.Coverage.glyphs, "|", *sorted(table.ClassDef2.classDefs))
                            )
            found[f"{record.ScriptTag}/{name.strip()}"] = lookups
    return found


LATIN = [
    ("A", "V", "-90"),
    ("fill005A", "A", "-20"),
    ("fill05D0", "fill05D0", "-5"),
    ("A", "fill005A", "|", "V", "fill05D0"),
]


def test_takes_the_office_gpos_pair_lookups_for_carlito(tmp_path: Path, capsys: Any) -> None:
    base, office = faces(tmp_path, "Carlito", CALIBRI, GPOS)
    open_draft.main(
        [str(tmp_path / "out"), str(base), str(office), "--base", "carlito", "--fill", "--share"]
    )
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == (
        "CelebornCFDraft1-Regular.ttf\t4 advances\t2 kerning pairs\t0 shared\t1 decomposed\t2 empty"
    )
    font: Any = TTFont(tmp_path / "out" / "CelebornCFDraft1-Regular.ttf")
    assert kerned(font) == {
        "DFLT/dflt": [],
        "latn/dflt": LATIN,
        "latn/TRK": LATIN,
        "hebr/dflt": [("fill05D0", "A", "-7")],
    }
    assert font["kern"].kernTables[0].kernTable == {("A", "V"): -90, ("fill005A", "A"): -20}
    assert font["name"].getDebugName(1) == "Celeborn CF"
    assert font["name"].getDebugName(4) == "Celeborn CF draft 1 Regular"
    assert font["name"].getDebugName(6) == "CelebornCFDraft1-Regular"
    assert font["hmtx"]["A"][0] == 1300
    assert font["OS/2"].sCapHeight == 1400


def test_gives_no_kern_table_when_the_office_font_has_none(tmp_path: Path, capsys: Any) -> None:
    base, office = faces(tmp_path, "Cousine", COURIER, GPOS)
    for path in office.glob("*.ttf"):
        face: Any = TTFont(path)
        del face["kern"]
        face.save(path)
    open_draft.main([str(tmp_path / "out"), str(base), str(office), "--base", "cousine"])
    assert capsys.readouterr().out.splitlines()[0] == (
        "CurunirCFDraft1-Regular.ttf\t4 advances\t0 kerning pairs"
    )
    font: Any = TTFont(tmp_path / "out" / "CurunirCFDraft1-Regular.ttf")
    assert "kern" not in font
    assert kerned(font)["latn/dflt"][0] == ("A", "V", "-90")
    assert font["name"].getDebugName(1) == "Curunír CF"
    assert font["name"].getDebugName(6) == "CurunirCFDraft1-Regular"


def test_shares_the_glyph_of_the_office_font_also_for_a_character_that_the_face_lacks(
    tmp_path: Path,
) -> None:
    built(
        tmp_path / "face.ttf", {"hyphen": (600, 0x2D), "nbsp": (500, 0xA0), "A": (1200, 0x41)}, "F"
    )
    built(tmp_path / "office.ttf", {"hyphen": (680, 0x2D), "A": (1300, 0x41)}, "O")
    office: Any = TTFont(tmp_path / "office.ttf")
    for subtable in office["cmap"].tables:
        subtable.cmap.update({0xA0: "A", 0x2010: "hyphen", 0x2011: "hyphen", 0x1D400: "A"})
    font: Any = TTFont(tmp_path / "face.ttf")
    assert open_draft.share(font, office) == 3
    cmap = font.getBestCmap()
    assert [cmap[code] for code in (0x2D, 0x2010, 0x2011, 0xA0)] == [
        "hyphen",
        "hyphen",
        "hyphen",
        "A",
    ]
    assert 0x1D400 not in cmap


APTOS = ("Aptos", "Aptos-Bold", "Aptos-Italic", "Aptos-BoldItalic")


def test_keeps_the_base_gpos_and_takes_the_kern_table_for_intos(tmp_path: Path) -> None:
    base, office = faces(tmp_path, "Intos", APTOS, GPOS)
    for style in STYLES:
        path = base / f"Intos-{style}.ttf"
        with_kerning(path, {}, "languagesystem DFLT dflt;\nfeature kern { pos A V -77; } kern;\n")
        vertical = FontBuilder(font=TTFont(path))
        vertical.setupVerticalHeader(ascent=500, descent=-500)
        vertical.setupVerticalMetrics({name: (1000, 0) for name in vertical.font.getGlyphOrder()})
        vertical.save(path)
    open_draft.main(
        [str(tmp_path / "out"), str(base), str(office), "--base", "intos"], write=lambda _: None
    )
    font: Any = TTFont(tmp_path / "out" / "IntosCFDraft1-Italic.ttf")
    # The base's own pair, at the draft's em of 2048 from the base's 1000.
    assert kerned(font) == {"DFLT/dflt": [("A", "V", "-158")]}
    assert font["kern"].kernTables[0].kernTable == {("A", "V"): -90}
    assert font["name"].getDebugName(1) == "Intos CF"
    assert "vmtx" not in font


def test_builds_a_face_for_each_of_the_three_faces_of_aptos_display(tmp_path: Path) -> None:
    names = ("AptosDisplay", "AptosDisplay-Bold", "AptosDisplay-Italic")
    base, office = faces(tmp_path, "IntosDisplay", names, GPOS, word="aptos-display")
    lines: list[str] = []
    open_draft.main(
        [str(tmp_path / "out"), str(base), str(office), "--base", "intos-display"],
        write=lines.append,
    )
    built_faces = sorted(path.name for path in (tmp_path / "out").iterdir())
    assert built_faces == [
        "IntosDisplayCFDraft1-Bold.ttf",
        "IntosDisplayCFDraft1-Italic.ttf",
        "IntosDisplayCFDraft1-Regular.ttf",
    ]
    assert len(lines) == len(names)
    font: Any = TTFont(tmp_path / "out" / "IntosDisplayCFDraft1-Italic.ttf")
    assert font["name"].getDebugName(1) == "Intos Display CF"


def test_drops_the_vertical_tables_that_the_office_face_lacks() -> None:
    font: Any = TTFont()
    font["vhea"], font["vmtx"] = newTable("vhea"), newTable("vmtx")
    office: Any = TTFont()
    office["vmtx"] = newTable("vmtx")
    open_draft.drop_vertical(font, office)
    assert "vhea" not in font
    assert "vmtx" in font


def test_adds_a_wide_map_when_the_office_font_maps_a_character_beyond_the_first_plane(
    tmp_path: Path,
) -> None:
    base: Any = TTFont(face(tmp_path / "base.ttf", 2048, {0x41: (0, 10, 0, 10)}))
    office: Any = TTFont(face(tmp_path / "office.ttf", 2048, {0x41: None, 0x1D400: None}))
    narrow: Any = TTFont(face(tmp_path / "narrow.ttf", 2048, {0x41: None}))
    open_draft.add_wide_map(base, narrow)
    assert [table.format for table in base["cmap"].tables] == [4, 4]
    open_draft.add_wide_map(base, office)
    wide = base["cmap"].getcmap(3, 10)
    assert wide.format == 12
    assert wide.cmap == {0x41: "u0041"}
    open_draft.add_wide_map(base, office)
    assert len(base["cmap"].tables) == 3


def test_drops_a_lookup_whose_glyphs_the_face_lacks(tmp_path: Path) -> None:
    features = "languagesystem DFLT dflt;\nfeature kern { pos g6 g6 -5; } kern;\n"
    base, office = faces(tmp_path, "Carlito", CALIBRI, features)
    open_draft.main(
        [str(tmp_path / "out"), str(base), str(office), "--base", "carlito"], write=lambda _: None
    )
    gpos: Any = TTFont(tmp_path / "out" / "CelebornCFDraft1-Bold.ttf")["GPOS"].table
    assert gpos.LookupList.LookupCount == 0
    assert gpos.FeatureList.FeatureCount == 0


def test_writes_the_kern_pairs_as_a_gpos_feature_for_arimo(tmp_path: Path, capsys: Any) -> None:
    base, office = faces(tmp_path, "Arimo", ARIAL, GPOS)
    open_draft.main([str(tmp_path / "out"), str(base), str(office), "--as-office", "--draft", "4"])
    assert capsys.readouterr().out.splitlines()[3] == (
        "ArimoCFDraft4-BoldItalic.ttf\t4 advances\t1 kerning pairs"
    )
    font: Any = TTFont(tmp_path / "out" / "ArimoCFDraft4-BoldItalic.ttf")
    assert kerned(font)["latn/dflt"] == [("A", "V", "-90")]
    assert font["name"].getDebugName(1) == "Arial"
    assert font["name"].getDebugName(6) == "Arial-BoldItalicMT"
    assert font["name"].getDebugName(5) == "Version 7.06"
    assert font["head"].unitsPerEm == 2048


def test_finds_arial_narrow_by_its_files_in_capitals_for_arimo_narrow(tmp_path: Path) -> None:
    base, office = faces(tmp_path, "Arimo", NARROW, word="ARIALN")
    for path in office.iterdir():
        path.rename(path.with_name(path.name.upper()))
    for path in base.glob("*.ttf"):
        layout: Any = TTFont(path, lazy=False)
        addOpenTypeFeaturesFromString(
            layout,
            "feature liga { sub A V by accA; } liga;\n@A = [A];\ntable GDEF {\n"
            "GlyphClassDef @A, , , ;\n} GDEF;\n",
        )
        layout.save(path)
    lines: list[str] = []
    open_draft.main(
        [str(tmp_path / "out"), str(base), str(office), "--base", "arimo-narrow"], lines.append
    )
    assert [line.split("\t")[0] for line in lines] == [
        "ArimoNarrowCFDraft1-Regular.ttf",
        "ArimoNarrowCFDraft1-Bold.ttf",
        "ArimoNarrowCFDraft1-Italic.ttf",
        "ArimoNarrowCFDraft1-BoldItalic.ttf",
    ]
    font: Any = TTFont(tmp_path / "out" / "ArimoNarrowCFDraft1-Bold.ttf")
    assert font["name"].getDebugName(1) == "Arimo Narrow CF"
    # Arial Narrow has a kern table and no GSUB, GPOS or GDEF; the draft follows.
    assert [tag in font for tag in ("kern", "GSUB", "GPOS", "GDEF")] == [True, False, False, False]


def test_takes_the_older_os2_version_of_the_office_face(tmp_path: Path) -> None:
    base, office = faces(tmp_path, "Arimo", ARIAL)
    for path in office.glob("*.ttf"):
        older: Any = TTFont(path, lazy=False)
        older["OS/2"].version = 1
        older.save(path)
    open_draft.main([str(tmp_path / "out"), str(base), str(office)], write=lambda _: None)
    os2: Any = TTFont(tmp_path / "out" / "ArimoCFDraft1-Regular.ttf")["OS/2"]
    assert os2.version == 1
    assert not hasattr(os2, "sxHeight")
    theirs: Any = TTFont(office / "windows-arial-regular.ttf")["OS/2"]
    assert os2.usWinAscent == theirs.usWinAscent


def test_keeps_its_os2_version_beside_an_office_face_of_version_2(tmp_path: Path) -> None:
    base, office = faces(tmp_path, "Arimo", ARIAL)
    for path in office.glob("*.ttf"):
        older: Any = TTFont(path, lazy=False)
        older["OS/2"].version = 2
        older.save(path)
    assert TTFont(base / "Arimo-Regular.ttf")["OS/2"].version == 3
    open_draft.main([str(tmp_path / "out"), str(base), str(office)], write=lambda _: None)
    assert TTFont(tmp_path / "out" / "ArimoCFDraft1-Regular.ttf")["OS/2"].version == 3


def test_names_a_release_by_the_office_version(tmp_path: Path) -> None:
    base, office = faces(tmp_path, "Arimo", ARIAL)
    open_draft.main(
        [str(tmp_path / "out"), str(base), str(office), "--release", "2"], write=lambda _: None
    )
    font: Any = TTFont(tmp_path / "out" / "ArimoCF-Italic.ttf")
    assert font["name"].getDebugName(4) == "Arimo CF Italic"
    assert font["name"].getDebugName(5) == "Version 7.06.2"
    assert font["name"].getDebugName(3) == "7.06.2;ArimoCF-Italic"
    assert font["head"].fontRevision == pytest.approx(7.06)


def test_takes_the_head_revision_without_a_version_string(tmp_path: Path) -> None:
    path = tmp_path / "face.ttf"
    built(path, OFFICE_GLYPHS, "ArialMT", version="none")
    font: Any = TTFont(path)
    font["head"].fontRevision = 5.5
    assert open_draft.office_version(font) == "5.50"


def test_unhints_the_face(tmp_path: Path) -> None:
    path = tmp_path / "face.ttf"
    built(path, BASE_GLYPHS, "Arimo-Regular")
    font: Any = TTFont(path)
    font["fpgm"] = newTable("fpgm")
    font["fpgm"].program = open_draft.empty_program()
    open_draft.unhint(font)
    assert "fpgm" not in font
    assert (font["maxp"].maxZones, font["maxp"].maxStorage) == (1, 0)


def test_stores_the_glyph_names_of_a_base_that_stores_none(tmp_path: Path) -> None:
    base, office = faces(tmp_path, "Carlito", CALIBRI, GPOS)
    path = base / "Carlito-Regular.ttf"
    font: Any = TTFont(path)
    font["post"].formatType = 3.0
    font.save(path)
    unnamed = TTFont(path).getGlyphOrder()
    open_draft.main(
        [str(tmp_path / "out"), str(base), str(office), "--base", "carlito", "--fill"],
        write=lambda _: None,
    )
    draft: Any = TTFont(tmp_path / "out" / "CelebornCFDraft1-Regular.ttf")
    assert draft["post"].formatType == 2.0
    assert draft.getGlyphOrder()[: len(unnamed)] == unnamed
    assert "fill005A" in draft.getGlyphOrder()


def test_stops_without_an_office_face(tmp_path: Path) -> None:
    base, office = faces(tmp_path, "Carlito", CALIBRI)
    (office / "windows-calibri-bold.ttf").unlink()
    with pytest.raises(SystemExit, match="no face Calibri-Bold"):
        open_draft.main(
            [str(tmp_path / "out"), str(base), str(office), "--base", "carlito"],
            write=lambda _: None,
        )


def test_refuses_a_release_with_the_office_names(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        open_draft.main(
            [str(tmp_path), str(tmp_path), str(tmp_path), "--release", "1", "--as-office"]
        )


def test_takes_the_italic_angle_of_the_office_face(tmp_path: Path) -> None:
    base, office = faces(tmp_path, "Arimo", ARIAL)
    for path in office.glob("*.ttf"):
        font: Any = TTFont(path, lazy=False)
        font["post"].italicAngle = -9.75
        font.save(path)
    open_draft.main([str(tmp_path / "out"), str(base), str(office)], write=lambda _: None)
    draft: Any = TTFont(tmp_path / "out" / "ArimoCFDraft1-Regular.ttf")
    assert draft["post"].italicAngle == -9.75


def test_takes_both_code_page_ranges_of_the_office_face(tmp_path: Path) -> None:
    base, office = faces(tmp_path, "Arimo", ARIAL)
    for path in office.glob("*.ttf"):
        font: Any = TTFont(path, lazy=False)
        font["OS/2"].ulCodePageRange1, font["OS/2"].ulCodePageRange2 = 0x400001FF, 0xFFFF0000
        font.save(path)
    open_draft.main([str(tmp_path / "out"), str(base), str(office)], write=lambda _: None)
    os2: Any = TTFont(tmp_path / "out" / "ArimoCFDraft1-Regular.ttf")["OS/2"]
    assert (os2.ulCodePageRange1, os2.ulCodePageRange2) == (0x400001FF, 0xFFFF0000)


def add_vertical(font: Any, ascent: int, descent: int, line_gap: int, height: int) -> None:
    """Adds `vhea` and `vmtx` tables to `font` with `height` advance height for every glyph."""
    vhea: Any = newTable("vhea")
    vhea.tableVersion = 0x00011000
    vhea.ascent, vhea.descent, vhea.lineGap = ascent, descent, line_gap
    vhea.advanceHeightMax, vhea.minTopSideBearing, vhea.minBottomSideBearing = height, 0, 0
    vhea.yMaxExtent, vhea.caretSlopeRise, vhea.caretSlopeRun, vhea.caretOffset = height, 0, 1, 0
    vhea.reserved0 = vhea.reserved1 = vhea.reserved2 = vhea.reserved3 = vhea.reserved4 = 0
    vhea.metricDataFormat = 0
    vhea.numberOfVMetrics = len(font.getGlyphOrder())
    vmtx: Any = newTable("vmtx")
    vmtx.metrics = {name: (height, 0) for name in font.getGlyphOrder()}
    font["vhea"], font["vmtx"] = vhea, vmtx


def test_splits_shared_base_glyph_when_office_advances_differ(tmp_path: Path) -> None:
    base, office = faces(tmp_path, "Arimo", ARIAL)
    # Map U+0041 and U+00AD in base to one glyph (with vertical tables!) while Office differs.
    b_path = base / "Arimo-Regular.ttf"
    b_font: Any = TTFont(b_path)
    add_vertical(b_font, 1024, -1024, 0, 2000)
    for sub in b_font["cmap"].tables:
        if sub.isUnicode():
            sub.cmap[0x00AD] = sub.cmap[0x0041]
    b_font.save(b_path)
    for o_path in office.glob("*.ttf"):
        o_font: Any = TTFont(o_path)
        add_vertical(o_font, 1000, -1000, 0, 2048)
        open_draft.add_glyph(o_font, "shy", 0x00AD, 1500, (2048, 50))
        o_font["maxp"].numGlyphs = len(o_font.getGlyphOrder())
        o_font["hhea"].numberOfHMetrics = len(o_font.getGlyphOrder())
        o_font.save(o_path)
    open_draft.main([str(tmp_path / "out"), str(base), str(office)], write=lambda _: None)
    draft: Any = TTFont(tmp_path / "out" / "ArimoCFDraft1-Regular.ttf")
    cmap = draft.getBestCmap()
    assert cmap[0x0041] != cmap[0x00AD]
    assert draft["hmtx"][cmap[0x00AD]][0] == 1500
    assert draft["vmtx"].metrics[cmap[0x00AD]] == (2048, 50)


def test_copies_vhea_and_vmtx_and_keeps_vmtx_valid_after_fill(tmp_path: Path) -> None:
    base, office = faces(tmp_path, "Arimo", ARIAL)
    for path in base.glob("*.ttf"):
        font: Any = TTFont(path)
        add_vertical(font, 1024, -1024, 0, 2000)
        font.save(path)
    for path in office.glob("*.ttf"):
        office_font: Any = TTFont(path)
        open_draft.add_glyph(office_font, "extra", 0x4E00, 2048)
        office_font["maxp"].numGlyphs = len(office_font.getGlyphOrder())
        office_font["hhea"].numberOfHMetrics = len(office_font.getGlyphOrder())
        add_vertical(office_font, 1000, -1000, 48, 2048)
        office_font["vmtx"].metrics["extra"] = (2048, 120)
        office_font.save(path)
    open_draft.main([str(tmp_path / "out"), str(base), str(office), "--fill"], write=lambda _: None)
    draft: Any = TTFont(tmp_path / "out" / "ArimoCFDraft1-Regular.ttf")
    assert (draft["vhea"].ascent, draft["vhea"].descent, draft["vhea"].lineGap) == (1000, -1000, 48)
    assert draft["vmtx"].metrics["fill4E00"] == (2048, 120)
    assert set(draft["vmtx"].metrics) == set(draft.getGlyphOrder())


def test_builds_empty_gpos_when_office_has_gpos_without_kern_pairs(tmp_path: Path) -> None:
    base, office = faces(tmp_path, "Arimo", ARIAL)
    for path in office.glob("*.ttf"):
        font: Any = TTFont(path)
        if "kern" in font:
            del font["kern"]
        font["GPOS"] = open_draft.empty_gpos()
        font.save(path)
    open_draft.main([str(tmp_path / "out"), str(base), str(office)], write=lambda _: None)
    draft: Any = TTFont(tmp_path / "out" / "ArimoCFDraft1-Regular.ttf")
    assert "GPOS" in draft
    assert draft["GPOS"].table.ScriptList.ScriptRecord[0].ScriptTag == "DFLT"


def test_prunes_unmapped_base_glyphs_to_office_coverage(tmp_path: Path) -> None:
    base, office = faces(tmp_path, "Arimo", ARIAL)
    for path in base.glob("*.ttf"):
        b_font: Any = TTFont(path)
        open_draft.add_glyph(b_font, "unusedCJK", 0x9999, 2048)
        b_font["maxp"].numGlyphs = len(b_font.getGlyphOrder())
        b_font["hhea"].numberOfHMetrics = len(b_font.getGlyphOrder())
        b_font.save(path)
    open_draft.main(
        [str(tmp_path / "out"), str(base), str(office), "--fill", "--prune"],
        write=lambda _: None,
    )
    draft: Any = TTFont(tmp_path / "out" / "ArimoCFDraft1-Regular.ttf")
    assert "unusedCJK" not in draft.getGlyphOrder()
    assert 0x0041 in draft.getBestCmap()


def test_upgrades_os2_version_for_xheight_and_drops_stray_math(tmp_path: Path) -> None:
    base, office = faces(tmp_path, "Arimo", ARIAL)
    for path in base.glob("*.ttf"):
        font: Any = TTFont(path)
        font["OS/2"].version = 1
        math: Any = DefaultTable("MATH")
        math.data = b"\0\x01\0\0"
        font["MATH"] = math
        font.save(path)
    open_draft.main([str(tmp_path / "out"), str(base), str(office)], write=lambda _: None)
    draft: Any = TTFont(tmp_path / "out" / "ArimoCFDraft1-Regular.ttf")
    assert draft["OS/2"].version >= 2
    assert (draft["OS/2"].sxHeight, draft["OS/2"].sCapHeight) == (1000, 1400)
    assert "MATH" not in draft


def test_prune_with_fill_keeps_non_bmp_office_characters(tmp_path: Path) -> None:
    base, office = faces(tmp_path, "Arimo", ARIAL)
    for path in office.glob("*.ttf"):
        o_font: Any = TTFont(path)
        open_draft.add_wide_map(o_font, o_font)
        sub = open_draft.CmapSubtable.newSubtable(12)
        sub.platformID, sub.platEncID, sub.language = 3, 10, 0
        sub.cmap = dict(o_font.getBestCmap())
        o_font["cmap"].tables.append(sub)
        open_draft.add_glyph(o_font, "u11100", 0x11100, 1000)
        o_font["maxp"].numGlyphs = len(o_font.getGlyphOrder())
        o_font["hhea"].numberOfHMetrics = len(o_font.getGlyphOrder())
        o_font.save(path)
    open_draft.main(
        [str(tmp_path / "out"), str(base), str(office), "--fill", "--prune"],
        write=lambda _: None,
    )
    draft: Any = TTFont(tmp_path / "out" / "ArimoCFDraft1-Regular.ttf")
    assert 0x11100 in draft.getBestCmap()
