"""Tests for `tools/build/layout_sync.py`."""

from pathlib import Path
from typing import Any

import pytest
from faces import face, rectangle
from fontTools.otlLib import builder as otl
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import _g_l_y_f as glyf_mod
from fontTools.ttLib.tables import otTables

import build
import layout_sync
import outline_check

OT: Any = otTables


def _add_glyph(font: TTFont, name: str, box: tuple[int, int, int, int] | None, adv: int) -> None:
    glyf: Any = font["glyf"]
    hmtx: Any = font["hmtx"]
    glyph = rectangle(box).glyph()
    glyph.recalcBounds(glyf)
    order = [*font.getGlyphOrder(), name]
    font.setGlyphOrder(order)
    glyf.setGlyphOrder(order)
    glyf.glyphs[name] = glyph
    hmtx.metrics[name] = (adv, box[0] if box else 0)


def _add_composite(font: TTFont, name: str, base_glyph: str, x: int, adv: int) -> None:
    glyf: Any = font["glyf"]
    hmtx: Any = font["hmtx"]
    comp = glyf_mod.GlyphComponent()
    comp.glyphName, comp.x, comp.y, comp.flags = base_glyph, x, 0, 0x2
    glyph: Any = glyf_mod.Glyph()
    glyph.numberOfContours = -1
    glyph.components = [comp]
    glyph.recalcBounds(glyf)
    order = [*font.getGlyphOrder(), name]
    font.setGlyphOrder(order)
    glyf.setGlyphOrder(order)
    glyf.glyphs[name] = glyph
    hmtx.metrics[name] = (adv, int(glyph.xMin))


def _make_ot_table(
    tag: str,
    script_tag: str,
    features: list[tuple[str, list[int]]],
    lookups: list[Any],
    lang_tag: str | None = None,
) -> Any:
    wrapper: Any = newTable(tag)
    table = getattr(OT, tag)()
    table.Version = 0x00010000
    table.LookupList = OT.LookupList()
    table.LookupList.Lookup = lookups
    table.LookupList.LookupCount = len(lookups)
    table.FeatureList = OT.FeatureList()
    table.FeatureList.FeatureRecord = []
    for ftag, lindices in features:
        frec: Any = OT.FeatureRecord()
        frec.FeatureTag = ftag
        frec.Feature = OT.Feature()
        frec.Feature.FeatureParams = None
        frec.Feature.LookupListIndex = list(lindices)
        frec.Feature.LookupCount = len(lindices)
        table.FeatureList.FeatureRecord.append(frec)
    table.FeatureList.FeatureCount = len(features)
    lang: Any = OT.LangSys()
    lang.LookupOrder = None
    lang.ReqFeatureIndex = 0xFFFF
    lang.FeatureIndex = list(range(len(features)))
    lang.FeatureCount = len(features)
    script: Any = OT.Script()
    script.DefaultLangSys = lang
    script.LangSysRecord = []
    if lang_tag:
        lrec: Any = OT.LangSysRecord()
        lrec.LangSysTag = lang_tag
        lrec.LangSys = lang
        script.LangSysRecord.append(lrec)
    script.LangSysCount = len(script.LangSysRecord)
    srec: Any = OT.ScriptRecord()
    srec.ScriptTag = script_tag.ljust(4)
    srec.Script = script
    table.ScriptList = OT.ScriptList()
    table.ScriptList.ScriptRecord = [srec]
    table.ScriptList.ScriptCount = 1
    wrapper.table = table
    return wrapper


def _add_gdef(font: TTFont, classes: dict[str, int], mark_sets: list[list[str]]) -> None:
    gdef: Any = newTable("GDEF")
    table = OT.GDEF()
    table.Version = 0x00010002 if mark_sets else 0x00010000
    table.GlyphClassDef = OT.GlyphClassDef()
    table.GlyphClassDef.classDefs = dict(classes)
    table.AttachList = None
    table.LigCaretList = None
    table.MarkAttachClassDef = None
    if mark_sets:
        mgs = OT.MarkGlyphSetsDef()
        mgs.MarkSetTableFormat = 1
        mgs.Coverage = []
        for glyphs in mark_sets:
            cov = OT.Coverage()
            cov.glyphs = list(glyphs)
            mgs.Coverage.append(cov)
        mgs.MarkSetCount = len(mgs.Coverage)
        table.MarkGlyphSetsDef = mgs
    else:
        table.MarkGlyphSetsDef = None
    gdef.table = table
    font["GDEF"] = gdef


def _make_chain_pos(glyph: str, nested_idx: int, glyph_map: dict[str, int]) -> Any:
    sub: Any = OT.ChainContextPos()
    sub.Format = 3
    sub.BacktrackCoverage, sub.BacktrackGlyphCount = [], 0
    sub.InputCoverage = [otl.buildCoverage([glyph], glyph_map)]
    sub.InputGlyphCount = 1
    sub.LookAheadCoverage, sub.LookAheadGlyphCount = [], 0
    rec: Any = OT.PosLookupRecord()
    rec.SequenceIndex, rec.LookupListIndex = 0, nested_idx
    sub.PosLookupRecord, sub.PosCount = [rec], 1
    return otl.buildLookup([sub])


def _wrap_extension(lookup: Any, ext_type: int) -> Any:
    ext_sub = OT.ExtensionPos() if ext_type == 9 else OT.ExtensionSubst()
    ext_sub.Format = 1
    ext_sub.ExtensionLookupType = lookup.LookupType
    ext_sub.ExtSubTable = lookup.SubTable[0]
    ext_sub.ExtSubTable.LookupType = lookup.LookupType
    wrapped = otl.buildLookup([ext_sub])
    wrapped.LookupType = ext_type
    return wrapped


def test_shift_outline_and_xmin(tmp_path: Path):
    path = face(tmp_path / "f.ttf", 2048, {0x41: (100, 500, 0, 700), 0x20: None})
    font = TTFont(path)
    _add_composite(font, "A.comp", "u0041", 50, 600)
    assert layout_sync.glyph_xmin(font, "u0041") == 100
    assert layout_sync.glyph_xmin(font, "u0020") is None
    assert layout_sync.glyph_xmin(font, "missing") is None
    layout_sync.shift_outline(font, "u0041", 0)
    assert layout_sync.glyph_xmin(font, "u0041") == 100
    layout_sync.shift_outline(font, "u0041", 40)
    assert layout_sync.glyph_xmin(font, "u0041") == 140
    assert font["hmtx"].metrics["u0041"][1] == 140
    layout_sync.shift_outline(font, "A.comp", -20)
    assert layout_sync.glyph_xmin(font, "A.comp") == 170


def test_shift_anchors_all_lookup_types(tmp_path: Path):
    path = face(
        tmp_path / "a.ttf",
        2048,
        {0x41: (100, 500, 0, 700), 0x301: (20, 80, 750, 850), 0x302: (30, 90, 880, 960)},
    )
    font = TTFont(path)
    gmap = font.getReverseGlyphMap()
    shared_anchor = otl.buildAnchor(200, 700)
    mb_sub = otl.buildMarkBasePosSubtable(
        {"u0301": (0, otl.buildAnchor(50, 700))}, {"u0041": {0: shared_anchor}}, gmap
    )
    mm_sub = OT.MarkMarkPos()
    mm_sub.Format = 1
    mm_sub.Mark1Coverage = otl.buildCoverage(["u0302"], gmap)
    mm_sub.Mark2Coverage = otl.buildCoverage(["u0301"], gmap)
    mm_sub.ClassCount = 1
    mm_sub.Mark1Array = otl.buildMarkArray({"u0302": (0, otl.buildAnchor(60, 850))}, gmap)
    m2rec = OT.Mark2Record()
    m2rec.Mark2Anchor = [shared_anchor]
    mm_sub.Mark2Array = OT.Mark2Array()
    mm_sub.Mark2Array.Mark2Record = [m2rec]
    mm_sub.Mark2Array.Mark2Count = 1
    ml_sub = otl.buildMarkLigPosSubtable(
        {"u0301": (0, otl.buildAnchor(50, 700))},
        {"u0041": [{0: otl.buildAnchor(150, 700)}]},
        gmap,
    )
    cur_sub = otl.buildCursivePosSubtable(
        {"u0041": (otl.buildAnchor(10, 0), otl.buildAnchor(400, 0))}, gmap
    )
    empty_lookup = OT.Lookup()
    empty_lookup.LookupType = 4
    empty_lookup.SubTable = []
    lookups = [
        otl.buildLookup([mb_sub]),
        _wrap_extension(otl.buildLookup([mm_sub]), 9),
        otl.buildLookup([ml_sub]),
        otl.buildLookup([cur_sub]),
        empty_lookup,
    ]
    layout_sync.shift_anchors(lookups, {"u0041": 30, "u0301": -10, "u0302": 15})
    assert mb_sub.BaseArray.BaseRecord[0].BaseAnchor[0].XCoordinate == 230
    assert mb_sub.MarkArray.MarkRecord[0].MarkAnchor.XCoordinate == 40
    assert mm_sub.Mark2Array.Mark2Record[0].Mark2Anchor[0].XCoordinate == 190
    assert mm_sub.Mark1Array.MarkRecord[0].MarkAnchor.XCoordinate == 75
    assert (
        ml_sub.LigatureArray.LigatureAttach[0].ComponentRecord[0].LigatureAnchor[0].XCoordinate
        == 180
    )
    assert cur_sub.EntryExitRecord[0].EntryAnchor.XCoordinate == 40
    assert cur_sub.EntryExitRecord[0].ExitAnchor.XCoordinate == 430


def test_sync_variant_advances(tmp_path: Path):
    path = face(tmp_path / "v.ttf", 2048, {0x0E0D: (50, 550, 0, 700), 0x0E45: (20, 220, 0, 700)})
    font = TTFont(path)
    font["hmtx"].metrics["u0E0D"] = (1200, 50)
    font["hmtx"].metrics["u0E45"] = (500, 20)
    _add_glyph(font, "u0E0D.less", (50, 550, 0, 700), 1000)
    _add_glyph(font, "u0E0D.same", (50, 550, 0, 700), 1200)
    _add_glyph(font, "lig_full", (50, 750, 0, 700), 1500)
    _add_glyph(font, "lig_short", (50, 250, 0, 700), 300)
    single = otl.buildLookup(
        [otl.buildSingleSubstSubtable({"u0E0D": "u0E0D.less", "u0E45": "u0E0D.same"})]
    )
    lig = otl.buildLookup(
        [
            otl.buildLigatureSubstSubtable(
                {("u0E0D", "u0E45"): "lig_full", ("u0E45", "u0E0D"): "lig_short"}
            )
        ]
    )
    font["GSUB"] = _make_ot_table("GSUB", "thai", [("ccmp", [0, 1])], [single, lig])
    ref_adv = {
        "u0E0D": 1000,
        "u0E45": 500,
        "u0E0D.less": 1000,
        "u0E0D.same": 500,
        "lig_full": 1500,
        "lig_short": 300,
    }
    moves = layout_sync.sync_variant_advances(
        font, ref_adv, {"u0E0D.less", "u0E0D.same", "lig_full", "lig_short"}
    )
    assert font["hmtx"].metrics["u0E0D.less"][0] == 1200
    assert moves["u0E0D.less"] == 100
    assert font["hmtx"].metrics["lig_full"][0] == 1700
    assert moves["lig_full"] == 100
    # lig_short had ref_adv=300, far from 1500, so it is untouched.
    assert font["hmtx"].metrics["lig_short"][0] == 300
    assert "lig_short" not in moves


def test_restore_base_scripts_cli(tmp_path: Path):
    base_path = Path(
        face(
            tmp_path / "Base-Regular.ttf",
            2048,
            {0x0E01: (100, 500, 0, 700), 0x0E48: (40, 120, 800, 950)},
        )
    )
    base = TTFont(base_path)
    base["hmtx"].metrics["u0E01"] = (600, 100)
    _add_glyph(base, "u0E01.alt", (100, 500, 0, 700), 600)
    gmap = base.getReverseGlyphMap()
    mb = otl.buildLookup(
        [
            otl.buildMarkBasePosSubtable(
                {"u0E48": (0, otl.buildAnchor(80, 800))},
                {"u0E01": {0: otl.buildAnchor(300, 720)}},
                gmap,
            )
        ]
    )
    mb.LookupFlag = layout_sync.USE_MARK_FILTERING_SET
    mb.MarkFilteringSet = 0
    kern = otl.buildLookup(
        [otl.buildSinglePosSubtable({"u0E01": otl.buildValue({"XAdvance": -20})}, gmap)]
    )
    base["GPOS"] = _make_ot_table("GPOS", "thai", [("mark", [0]), ("kern", [1])], [mb, kern])
    _add_gdef(base, {"u0E01": 1, "u0E48": 3}, [["u0E48"]])
    base.save(base_path)

    draft_path = tmp_path / "Draft-Regular.ttf"
    draft = TTFont(base_path)
    draft["hmtx"].metrics["u0E01"] = (700, 100)
    layout_sync.shift_outline(draft, "u0E01", 50)
    draft["GSUB"] = _make_ot_table(
        "GSUB",
        "thai",
        [("ccmp", [0])],
        [otl.buildLookup([otl.buildSingleSubstSubtable({"u0E01": "u0E01.alt"})])],
    )
    # Overwrite thai GPOS mark with bogus offset, keeping a distinct kern lookup.
    bogus_mb = otl.buildLookup(
        [
            otl.buildMarkBasePosSubtable(
                {"u0E48": (0, otl.buildAnchor(80, 800))},
                {"u0E01": {0: otl.buildAnchor(300, 1200)}},
                gmap,
            )
        ]
    )
    office_kern = otl.buildLookup(
        [otl.buildSinglePosSubtable({"u0E01": otl.buildValue({"XAdvance": -50})}, gmap)]
    )
    draft["GPOS"] = _make_ot_table(
        "GPOS", "thai", [("mark", [0]), ("kern", [1])], [bogus_mb, office_kern]
    )
    draft.save(draft_path)

    out_dir = tmp_path / "out"
    layout_sync.main(
        [str(out_dir), str(draft_path), "--base", str(base_path), "--keep-script", "thai"]
    )
    result = TTFont(out_dir / "Draft-Regular.ttf")
    assert result["hmtx"].metrics["u0E01.alt"][0] == 700
    gpos = result["GPOS"].table
    thai_rec = next(r for r in gpos.ScriptList.ScriptRecord if r.ScriptTag == "thai")
    feat_tags = [
        gpos.FeatureList.FeatureRecord[i].FeatureTag
        for i in thai_rec.Script.DefaultLangSys.FeatureIndex
    ]
    assert feat_tags == ["kern", "mark"]
    mark_fi = thai_rec.Script.DefaultLangSys.FeatureIndex[1]
    mark_lk = gpos.LookupList.Lookup[
        gpos.FeatureList.FeatureRecord[mark_fi].Feature.LookupListIndex[0]
    ]
    # Base anchor x shifted from 300 by +50 -> 350, y restored to 720 (not bogus 1200).
    base_anchor = mark_lk.SubTable[0].BaseArray.BaseRecord[0].BaseAnchor[0]
    assert (base_anchor.XCoordinate, base_anchor.YCoordinate) == (350, 720)
    # MarkFilteringSet remapped past existing mark set (0 -> 1).
    assert mark_lk.MarkFilteringSet == 1


def test_keep_script_without_base_exits(tmp_path: Path):
    path = face(tmp_path / "f.ttf", 2048, {0x41: (10, 100, 0, 500)})
    with pytest.raises(SystemExit, match="--base"):
        layout_sync.main([str(tmp_path / "out"), path, "--keep-script", "thai"])


def test_merge_borrowed_script_and_outline_check(tmp_path: Path):
    # Borrowed font at 1000 upem with Khmer consonant, coeng, unmapped glyphs, and GSUB/GPOS.
    src_path = Path(
        face(
            tmp_path / "Khmer-Regular.ttf",
            1000,
            {0x1780: (50, 450, 0, 600), 0x17D2: None, 0x17B6: (20, 220, 0, 600)},
        )
    )
    src = TTFont(src_path)
    src["hmtx"].metrics["u1780"] = (500, 50)
    src["hmtx"].metrics["u17D2"] = (0, 0)
    src["hmtx"].metrics["u17B6"] = (250, 20)
    _add_glyph(src, "coeng_ka", (40, 340, -250, -50), 0)
    _add_glyph(src, "ka_aa", (50, 680, 0, 600), 750)
    _add_glyph(src, "unused_unmapped", (0, 100, 0, 100), 100)
    lig_lk = otl.buildLookup(
        [
            otl.buildLigatureSubstSubtable(
                {("u17D2", "u1780"): "coeng_ka", ("u1780", "u17B6"): "ka_aa"}
            )
        ]
    )
    src["GSUB"] = _make_ot_table("GSUB", "khmr", [("blwf", [0])], [lig_lk], lang_tag="KHM ")
    gmap = src.getReverseGlyphMap()
    mb_lk = otl.buildLookup(
        [
            otl.buildMarkBasePosSubtable(
                {"coeng_ka": (0, otl.buildAnchor(150, -50))},
                {"u1780": {0: otl.buildAnchor(250, 0)}, "ka_aa": {0: otl.buildAnchor(350, 0)}},
                gmap,
            )
        ]
    )
    mb_lk.LookupFlag = layout_sync.USE_MARK_FILTERING_SET
    mb_lk.MarkFilteringSet = 0
    single_pos = otl.buildLookup(
        [otl.buildSinglePosSubtable({"coeng_ka": otl.buildValue({"YPlacement": -20})}, gmap)]
    )
    single_pos.LookupFlag = 1 << 8
    chain_pos = _make_chain_pos("coeng_ka", 1, gmap)
    src["GPOS"] = _make_ot_table("GPOS", "khmr", [("blwm", [0, 2])], [mb_lk, single_pos, chain_pos])
    _add_gdef(src, {"u1780": 1, "coeng_ka": 3, "ka_aa": 1}, [["coeng_ka"]])
    mac_def = OT.ClassDef()
    mac_def.classDefs = {"coeng_ka": 1}
    src["GDEF"].table.MarkAttachClassDef = mac_def
    src.save(src_path)

    # Host draft face at 2048 upem: mapped Khmer chars (shifted sideways by +60) and a base glyph.
    factor = 0.9
    scale = factor * 2048 / 1000
    base_path = Path(face(tmp_path / "HostBase-Regular.ttf", 2048, {0x41: (100, 400, 0, 700)}))
    draft_path = tmp_path / "Host-Regular.ttf"
    draft = TTFont(base_path)
    for cp, adv, dx in ((0x1780, 1200, 60), (0x17D2, 0, 0), (0x17B6, 600, 0)):
        name = f"u{cp:04X}"
        g = layout_sync.scaled(src, name, scale)
        g.recalcBounds(draft["glyf"])
        if dx and g.numberOfContours > 0:
            g.coordinates.translate((dx, 0))
            g.recalcBounds(draft["glyf"])
        order = [*draft.getGlyphOrder(), name]
        draft.setGlyphOrder(order)
        draft["glyf"].setGlyphOrder(order)
        draft["glyf"].glyphs[name] = g
        draft["hmtx"].metrics[name] = (adv, int(g.xMin) if g.numberOfContours else 0)
        for tbl in draft["cmap"].tables:
            if tbl.isUnicode():
                tbl.cmap[cp] = name
    draft.save(draft_path)

    out_dir = tmp_path / "out"
    layout_sync.main(
        [
            str(out_dir),
            str(draft_path),
            "--borrowed-script",
            "khmr",
            "Noto Sans Khmer",
            str(src_path),
            str(factor),
        ]
    )
    out_face = out_dir / "Host-Regular.ttf"
    tsv = out_dir / "Host-Regular.ttf.layout-borrowed.tsv"
    result = TTFont(out_face)
    order = result.getGlyphOrder()
    assert "khmr_coeng_ka" in order
    assert "khmr_ka_aa" in order
    assert "khmr_unused_unmapped" not in order
    # ka_aa synced to 1200 + 600 = 1800 (from scaled 750 * 0.9 * 2.048 = 1382).
    assert result["hmtx"].metrics["khmr_ka_aa"][0] == 1800
    assert result["hmtx"].metrics["khmr_coeng_ka"][0] == 0
    # u1780 is centered inside adv=1200 (preserving src's offset without amplifying skew),
    # and its GPOS base anchor shifts by the same net horizontal move from scaled src.
    scaled_xmin = round(50 * scale)
    scaled_width = round(450 * scale) - scaled_xmin
    balanced_xmin = round((1200 - scaled_width) * 0.5)
    net_shift = balanced_xmin - scaled_xmin
    assert layout_sync.glyph_xmin(result, "u1780") == balanced_xmin
    gpos = result["GPOS"].table
    mb_sub = gpos.LookupList.Lookup[0].SubTable[0]
    u1780_idx = mb_sub.BaseCoverage.glyphs.index("u1780")
    assert (
        mb_sub.BaseArray.BaseRecord[u1780_idx].BaseAnchor[0].XCoordinate
        == round(250 * scale) + net_shift
    )
    # MarkAttachClass 1 on single_pos promoted to USE_MARK_FILTERING_SET with a new mark set.
    promoted = gpos.LookupList.Lookup[1]
    assert promoted.LookupFlag == layout_sync.USE_MARK_FILTERING_SET
    assert promoted.MarkFilteringSet == 1
    assert result["GDEF"].table.MarkGlyphSetsDef.Coverage[1].glyphs == ["khmr_coeng_ka"]
    # Verify outline_check.py passes for every glyph when passed both borrowed lists!
    mapped_tsv = tmp_path / "mapped.tsv"
    mapped_tsv.write_text(
        f"u1780\t1780\tNoto Sans Khmer\tu1780\t{factor}\t60\n"
        f"u17B6\t17B6\tNoto Sans Khmer\tu17B6\t{factor}\t0\n"
    )
    with pytest.raises(SystemExit) as exited:
        outline_check.main(
            [
                str(out_face),
                str(base_path),
                "--borrowed",
                str(mapped_tsv),
                "--borrowed",
                str(tsv),
                "--font",
                "Noto Sans Khmer",
                str(src_path),
                str(factor),
            ],
            write=lambda _msg: None,
        )
    assert exited.value.code == 0


def test_build_layout_sync_noop(tmp_path: Path):
    font = build.Font(
        recipe={"font": "Test CF", "base": {"name": "Base"}},
        inputs=build.Inputs(),
        root=str(tmp_path),
        build=build.Build(str(tmp_path), 0, str(tmp_path / "log")),
        office=str(tmp_path),
        office_of={},
        device=str(tmp_path),
        measure=None,
    )
    assert build.layout_sync(font, str(tmp_path / "last")) == str(tmp_path / "last")


def test_shaped_advance_sync_and_context_format3_sort(tmp_path: Path):
    # Office face: Devanagari ka (0915) + virama (094D) + ssa (0937) shapes to a single ligature
    # with total advance 1100 (whereas Noto's raw scaled ligature is 1500).
    office_path = Path(
        face(
            tmp_path / "Office-Regular.ttf",
            2048,
            {0x0915: (60, 860, 0, 700), 0x094D: None, 0x0937: (60, 860, 0, 700)},
        )
    )
    office = TTFont(office_path)
    office["hmtx"].metrics["u0915"] = (900, 60)
    office["hmtx"].metrics["u094D"] = (0, 0)
    office["hmtx"].metrics["u0937"] = (900, 60)
    _add_glyph(office, "kssa_off", (60, 1040, 0, 700), 1100)
    office["GSUB"] = _make_ot_table(
        "GSUB",
        "dev2",
        [("akhn", [0])],
        [
            otl.buildLookup(
                [otl.buildLigatureSubstSubtable({("u0915", "u094D", "u0937"): "kssa_off"})]
            )
        ],
    )
    office.save(office_path)

    src_path = Path(
        face(
            tmp_path / "Deva-Regular.ttf",
            1000,
            {0x0915: (30, 430, 0, 600), 0x094D: None, 0x0937: (30, 430, 0, 600)},
        )
    )
    src = TTFont(src_path)
    src["hmtx"].metrics["u0915"] = (500, 30)
    src["hmtx"].metrics["u094D"] = (0, 0)
    src["hmtx"].metrics["u0937"] = (500, 30)
    _add_glyph(src, "kssa", (30, 630, 0, 600), 750)
    lig_lk = otl.buildLookup(
        [otl.buildLigatureSubstSubtable({("u0915", "u094D", "u0937"): "kssa"})]
    )
    # Add a ContextSubst Format 3 with intentionally unsorted Coverage list to verify sorting.
    ctx3 = OT.ContextSubst()
    ctx3.Format = 3
    cov = OT.Coverage()
    cov.glyphs = ["u0937", "u0915"]
    ctx3.Coverage = [cov]
    ctx3.GlyphCount = 1
    ctx3.SubstCount = 0
    ctx3.SubstLookupRecord = []
    ctx_lk = otl.buildLookup([ctx3])
    src["GSUB"] = _make_ot_table("GSUB", "dev2", [("akhn", [0, 1])], [lig_lk, ctx_lk])
    src.save(src_path)

    factor = 1.0
    scale = factor * 2048 / 1000
    base_path = Path(face(tmp_path / "Base-Regular.ttf", 2048, {0x41: (100, 400, 0, 700)}))
    draft_path = tmp_path / "Draft-Regular.ttf"
    draft = TTFont(base_path)
    for cp, adv in ((0x0915, 900), (0x094D, 0), (0x0937, 900)):
        name = f"u{cp:04X}"
        g = layout_sync.scaled(src, name, scale)
        g.recalcBounds(draft["glyf"])
        order = [*draft.getGlyphOrder(), name]
        draft.setGlyphOrder(order)
        draft["glyf"].setGlyphOrder(order)
        draft["glyf"].glyphs[name] = g
        draft["hmtx"].metrics[name] = (adv, int(g.xMin) if g.numberOfContours else 0)
        for tbl in draft["cmap"].tables:
            if tbl.isUnicode():
                tbl.cmap[cp] = name
    draft.save(draft_path)

    out_dir = tmp_path / "out"
    layout_sync.main(
        [
            str(out_dir),
            str(draft_path),
            "--office",
            str(office_path),
            "--borrowed-script",
            "dev2",
            "Noto Sans Devanagari",
            str(src_path),
            str(factor),
        ]
    )
    result = TTFont(out_dir / "Draft-Regular.ttf")
    # Unmapped kssa advance snapped from ~1536 directly to Office's 1100!
    assert result["hmtx"].metrics["dev2_kssa"][0] == 1100
    # ContextSubst Format 3 Coverage sorted by final glyph IDs!
    gmap = result.getReverseGlyphMap()
    ctx_sub = result["GSUB"].table.LookupList.Lookup[1].SubTable[0]
    ids = [gmap[g] for g in ctx_sub.Coverage[0].glyphs]
    assert ids == sorted(ids)
    # outline_check.py still passes with exit code 0!
    mapped_tsv = tmp_path / "mapped.tsv"
    mapped_tsv.write_text(
        "u0915\t0915\tNoto Sans Devanagari\tu0915\t1.0\t0\n"
        "u0937\t0937\tNoto Sans Devanagari\tu0937\t1.0\t0\n"
    )
    with pytest.raises(SystemExit) as exited:
        outline_check.main(
            [
                str(out_dir / "Draft-Regular.ttf"),
                str(base_path),
                "--borrowed",
                str(mapped_tsv),
                "--borrowed",
                str(out_dir / "Draft-Regular.ttf.layout-borrowed.tsv"),
                "--font",
                "Noto Sans Devanagari",
                str(src_path),
                "1.0",
            ],
            write=lambda _msg: None,
        )
    assert exited.value.code == 0


def test_balance_borrowed_glyphs_centers_on_office_ink_without_amplifying_skew(
    tmp_path: Path,
) -> None:
    office_p = Path(
        face(
            tmp_path / "Office.ttf",
            2048,
            {0x1780: (208, 1603, 0, 1100), 0x0EB3: (9, 876, 0, 1100)},
        )
    )
    src_p = Path(
        face(
            tmp_path / "Src.ttf",
            1000,
            {0x1780: (120, 610, 0, 550), 0x0EB3: (-200, 450, 0, 550)},
        )
    )
    draft_p = Path(
        face(
            tmp_path / "Draft.ttf",
            2048,
            {0x1780: (627, 1568, 0, 1100), 0x0EB3: (-300, 600, 0, 1100)},
        )
    )
    office_tt, src_tt, draft_tt = TTFont(office_p), TTFont(src_p), TTFont(draft_p)
    office_tt["hmtx"].metrics["u1780"] = (1725, 208)
    office_tt["hmtx"].metrics["u0EB3"] = (975, 9)
    src_tt["hmtx"].metrics["u1780"] = (620, 120)
    src_tt["hmtx"].metrics["u0EB3"] = (500, -200)
    draft_tt["hmtx"].metrics["u1780"] = (1725, 627)
    draft_tt["hmtx"].metrics["u0EB3"] = (975, -300)
    layout_sync._balance_borrowed_glyphs(
        draft_tt, src_tt, 1.92, {"u1780": "u1780", "u0EB3": "u0EB3"}, office_tt
    )
    g1780 = draft_tt["glyf"]["u1780"]
    lsb, rsb = g1780.xMin, 1725 - g1780.xMax
    assert (lsb, rsb) == (435, 349)
    # Left-overhanging vowel (sb[0] < -0.15 * src_adv) stays at its original overhang.
    assert draft_tt["glyf"]["u0EB3"].xMin == -300


def test_script_rise_shifts_unmapped_outlines_gpos_y_and_records_column_7(tmp_path: Path) -> None:
    src_path = Path(face(tmp_path / "Khmer-Regular.ttf", 1000, {0x1780: (50, 450, 0, 550)}))
    src = TTFont(src_path)
    src["hmtx"].metrics["u1780"] = (500, 50)
    _add_glyph(src, "coeng_ka", (40, 340, -250, -50), 0)
    lig_lk = otl.buildLookup([otl.buildLigatureSubstSubtable({("u1780", "u1780"): "coeng_ka"})])
    src["GSUB"] = _make_ot_table("GSUB", "khmr", [("blwf", [0])], [lig_lk])
    gmap = src.getReverseGlyphMap()
    mb_lk = otl.buildLookup(
        [
            otl.buildMarkBasePosSubtable(
                {"coeng_ka": (0, otl.buildAnchor(150, -50))},
                {"u1780": {0: otl.buildAnchor(250, 10)}},
                gmap,
            )
        ]
    )
    src["GPOS"] = _make_ot_table("GPOS", "khmr", [("blwm", [0])], [mb_lk])
    _add_gdef(src, {"u1780": 1, "coeng_ka": 3}, [])
    src.save(src_path)

    factor = 1.0
    scale = 2048 / 1000
    rise = 253
    base_path = Path(face(tmp_path / "Base-Regular.ttf", 2048, {0x41: (100, 400, 0, 700)}))
    draft_path = tmp_path / "Draft-Regular.ttf"
    draft = TTFont(base_path)
    g = layout_sync.scaled(src, "u1780", scale)
    g.coordinates.translate((0, rise))
    g.recalcBounds(draft["glyf"])
    order = [*draft.getGlyphOrder(), "u1780"]
    draft.setGlyphOrder(order)
    draft["glyf"].setGlyphOrder(order)
    draft["glyf"].glyphs["u1780"] = g
    draft["hmtx"].metrics["u1780"] = (1200, int(g.xMin))
    for tbl in draft["cmap"].tables:
        if tbl.isUnicode():
            tbl.cmap[0x1780] = "u1780"
    draft.save(draft_path)

    out_dir = tmp_path / "out"
    layout_sync.main(
        [
            str(out_dir),
            str(draft_path),
            "--borrowed-script",
            "khmr",
            "Noto Sans Khmer",
            str(src_path),
            str(factor),
            "--script-rise",
            "khmr",
            str(rise),
        ]
    )
    result = TTFont(out_dir / "Draft-Regular.ttf")
    coeng = result["glyf"]["khmr_coeng_ka"]
    assert coeng.yMin == round(-250 * scale) + rise
    mb_sub = result["GPOS"].table.LookupList.Lookup[0].SubTable[0]
    assert mb_sub.BaseArray.BaseRecord[0].BaseAnchor[0].YCoordinate == round(10 * scale) + rise
    assert mb_sub.MarkArray.MarkRecord[0].MarkAnchor.YCoordinate == round(-50 * scale) + rise
    tsv_line = (out_dir / "Draft-Regular.ttf.layout-borrowed.tsv").read_text().strip()
    assert tsv_line.endswith(f"\t{rise}")
    mapped_tsv = tmp_path / "mapped.tsv"
    mapped_tsv.write_text(f"u1780\t1780\tNoto Sans Khmer\tu1780\t1.0\t0\t{rise}\n")
    with pytest.raises(SystemExit) as exited:
        outline_check.main(
            [
                str(out_dir / "Draft-Regular.ttf"),
                str(base_path),
                "--borrowed",
                str(mapped_tsv),
                "--borrowed",
                str(out_dir / "Draft-Regular.ttf.layout-borrowed.tsv"),
                "--font",
                "Noto Sans Khmer",
                str(src_path),
                "1.0",
            ],
            write=lambda _msg: None,
        )
    assert exited.value.code == 0
