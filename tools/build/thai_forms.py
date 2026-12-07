"""thai_forms.py OUT OFFICE FACE --font NAME PATTERN FACTORS: gives a face the Thai `GSUB` forms
of the Office face OFFICE, drawing alternate glyphs from the borrowed Thai font NAME at its one
uniform factor for the face's style.

Observes with HarfBuzz which contextual Thai forms OFFICE uses:
- tail-less consonants (U+0E0D, U+0E10 before below vowels U+0E38..U+0E3A), drawn from the Thai
  font's `.less` alternates with the Office alternate's advance and left side bearing;
- decomposition of U+0E33 (SARA AM) into U+0E4D + U+0E32;
- raised tone marks (U+0E48..U+0E4C after above vowels or tone marks), drawn from the Thai font's
  `.small` alternates with zero advance and the Office alternate's left side bearing.

Each added glyph is scaled on both axes by the borrowed font's one factor for the style times the
face's units per em over the source font's and moved horizontally only, recorded in FACE.thai.tsv
in the same columns as `.borrowed.tsv` so `outline_check.py --borrowed` checks every glyph.

`uv run -q --with fonttools --with uharfbuzz python3 -I -B thai_forms.py OUT OFFICE FACE --font
NAME PATTERN FACTORS`
"""

import argparse
import importlib
import io
import os
import sys
from collections.abc import Callable, Sequence
from typing import Any

from fontTools.otlLib import builder as otl
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import otTables

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from borrowed_glyphs import STYLES, scaled, style_of, units_per_em

hb: Any = importlib.import_module("uharfbuzz")
OT_TABLES: Any = otTables

BASE_CLASS, MARK_CLASS = 1, 3
BELOW_VOWELS = (0x0E38, 0x0E39, 0x0E3A)
TAILLESS = ((0x0E0D, "uni0E0D.less"), (0x0E10, "uni0E10.less"))
SARA_AM, NIKHAHIT, SARA_AA = 0x0E33, 0x0E4D, 0x0E32
ABOVE_VOWELS = (0x0E31, 0x0E34, 0x0E35, 0x0E36, 0x0E37, 0x0E47, 0x0E4D, 0x0E4E)
TONE_MARKS = (
    (0x0E48, "uni0E48.small"),
    (0x0E49, "uni0E49.small"),
    (0x0E4A, "uni0E4A.small"),
    (0x0E4B, "uni0E4B.small"),
    (0x0E4C, "uni0E4C.small"),
)
PROBE_CONSONANT = 0x0E01
PROBE_ABOVE = 0x0E35


Shaper = Callable[[Sequence[int]], list[str]]


def shaper_of(font: TTFont) -> Shaper:
    """Returns a HarfBuzz shaper closure mapping codepoints to glyph names for `font`."""
    data = io.BytesIO()
    font.save(data)
    hb_font = hb.Font(hb.Face(data.getvalue()))
    order = font.getGlyphOrder()

    def shape(codepoints: Sequence[int]) -> list[str]:
        buf = hb.Buffer()
        buf.add_codepoints(list(codepoints))
        buf.guess_segment_properties()
        hb.shape(hb_font, buf, {})
        return [order[info.codepoint] for info in buf.glyph_infos]

    return shape


def ensure_gdef(font: TTFont) -> Any:  # noqa: ANN401 - fontTools table
    """Returns `font`'s `GDEF` table, creating a version 1.2 table if absent."""
    if "GDEF" not in font:
        gdef: Any = newTable("GDEF")
        gdef.table = OT_TABLES.GDEF()
        gdef.table.Version = 0x00010002
        gdef.table.GlyphClassDef = OT_TABLES.GlyphClassDef()
        gdef.table.GlyphClassDef.classDefs = {}
        gdef.table.AttachList = None
        gdef.table.LigCaretList = None
        gdef.table.MarkAttachClassDef = None
        gdef.table.MarkGlyphSetsDef = None
        font["GDEF"] = gdef
    table = font["GDEF"].table
    if table.GlyphClassDef is None:
        table.GlyphClassDef = OT_TABLES.GlyphClassDef()
        table.GlyphClassDef.classDefs = {}
    return table


def add_mark_filter_set(font: TTFont, glyphs: Sequence[str]) -> int:
    """Appends a `MarkGlyphSetsDef` coverage set for `glyphs` and returns its index."""
    gdef = ensure_gdef(font)
    if gdef.Version < 0x00010002 or gdef.MarkGlyphSetsDef is None:
        gdef.Version = 0x00010002
        gdef.MarkGlyphSetsDef = OT_TABLES.MarkGlyphSetsDef()
        gdef.MarkGlyphSetsDef.MarkSetTableFormat = 1
        gdef.MarkGlyphSetsDef.Coverage = []
    sets = gdef.MarkGlyphSetsDef
    sets.Coverage.append(otl.buildCoverage(list(glyphs), font.getReverseGlyphMap(rebuild=True)))
    sets.MarkSetCount = len(sets.Coverage)
    return len(sets.Coverage) - 1


def ensure_gsub(font: TTFont) -> Any:  # noqa: ANN401 - fontTools table
    """Returns `font`'s `GSUB` table, creating a minimal empty one if absent."""
    if "GSUB" in font:
        return font["GSUB"].table
    gsub = OT_TABLES.GSUB()
    gsub.Version = 0x00010000
    gsub.ScriptList = OT_TABLES.ScriptList()
    gsub.ScriptList.ScriptRecord, gsub.ScriptList.ScriptCount = [], 0
    gsub.FeatureList = OT_TABLES.FeatureList()
    gsub.FeatureList.FeatureRecord, gsub.FeatureList.FeatureCount = [], 0
    gsub.LookupList = OT_TABLES.LookupList()
    gsub.LookupList.Lookup, gsub.LookupList.LookupCount = [], 0
    table: Any = newTable("GSUB")
    table.table = gsub
    font["GSUB"] = table
    return gsub


def append_lookup(table: Any, lookup: Any) -> int:  # noqa: ANN401
    table.LookupList.Lookup.append(lookup)
    table.LookupList.LookupCount = len(table.LookupList.Lookup)
    return len(table.LookupList.Lookup) - 1


def attach_thai_ccmp(table: Any, lookup_indices: Sequence[int]) -> None:  # noqa: ANN401
    """Attaches `lookup_indices` to `GSUB` script `thai` feature `ccmp`."""
    if not lookup_indices:
        return
    feature = OT_TABLES.Feature()
    feature.FeatureParams = None
    feature.LookupListIndex = list(lookup_indices)
    feature.LookupCount = len(lookup_indices)
    feat_rec = OT_TABLES.FeatureRecord()
    feat_rec.FeatureTag, feat_rec.Feature = "ccmp", feature
    table.FeatureList.FeatureRecord.append(feat_rec)
    table.FeatureList.FeatureCount = len(table.FeatureList.FeatureRecord)
    feat_idx = len(table.FeatureList.FeatureRecord) - 1

    thai_rec = next((r for r in table.ScriptList.ScriptRecord if r.ScriptTag == "thai"), None)
    if thai_rec is None:
        lang = OT_TABLES.LangSys()
        lang.LookupOrder, lang.ReqFeatureIndex = None, 0xFFFF
        lang.FeatureIndex, lang.FeatureCount = [feat_idx], 1
        script = OT_TABLES.Script()
        script.DefaultLangSys, script.LangSysRecord, script.LangSysCount = lang, [], 0
        thai_rec = OT_TABLES.ScriptRecord()
        thai_rec.ScriptTag, thai_rec.Script = "thai", script
        table.ScriptList.ScriptRecord.append(thai_rec)
        table.ScriptList.ScriptRecord.sort(key=lambda r: r.ScriptTag)
        table.ScriptList.ScriptCount = len(table.ScriptList.ScriptRecord)
        return
    lang = thai_rec.Script.DefaultLangSys
    if lang is None:
        lang = OT_TABLES.LangSys()
        lang.LookupOrder, lang.ReqFeatureIndex = None, 0xFFFF
        lang.FeatureIndex, lang.FeatureCount = [feat_idx], 1
        thai_rec.Script.DefaultLangSys = lang
        return
    existing = next(
        (i for i in lang.FeatureIndex if table.FeatureList.FeatureRecord[i].FeatureTag == "ccmp"),
        None,
    )
    if existing is None:
        lang.FeatureIndex.append(feat_idx)
        lang.FeatureCount = len(lang.FeatureIndex)
    else:
        feat = table.FeatureList.FeatureRecord[existing].Feature
        feat.LookupListIndex = [*feat.LookupListIndex, *lookup_indices]
        feat.LookupCount = len(feat.LookupListIndex)


def add_alt_glyph(
    face: TTFont,
    office: TTFont,
    office_alt: str,
    source_name: str,
    source: TTFont,
    source_glyph: str,
    factor: float,
    code: int,
    glyph_class: int,
) -> tuple[str, str]:
    """Adds scaled `source_glyph` into `face` matching `office_alt`'s advance and LSB."""
    scale = factor * units_per_em(face) / units_per_em(source)
    glyph = scaled(source, source_glyph, scale)
    glyf: Any = face["glyf"]
    hmtx: Any = face["hmtx"]
    glyph.recalcBounds(glyf)
    office_adv, office_lsb = office["hmtx"].metrics[office_alt]
    move = office_lsb - glyph.xMin
    glyph.coordinates.translate((move, 0))
    glyph.recalcBounds(glyf)
    name = unique_name(face, source_glyph)
    order = [*face.getGlyphOrder(), name]
    face.setGlyphOrder(order)
    glyf.glyphs[name] = glyph
    glyf.glyphOrder = order
    hmtx.metrics[name] = (office_adv, office_lsb)
    ensure_gdef(face).GlyphClassDef.classDefs[name] = glyph_class
    line = f"{name}\t{code:04X}\t{source_name}\t{source_glyph}\t{factor}\t{move}"
    return name, line


def unique_name(face: TTFont, preferred: str) -> str:
    existing = set(face.getGlyphOrder())
    if preferred not in existing:
        return preferred
    suffix = 1
    while f"{preferred}.{suffix}" in existing:
        suffix += 1
    return f"{preferred}.{suffix}"


def build_chain(
    back: Sequence[Sequence[str]],
    inp: Sequence[Sequence[str]],
    ahead: Sequence[Sequence[str]],
    subst_lookup: int,
    glyph_map: dict[str, int],
) -> Any:  # noqa: ANN401
    """Builds a format-3 `ChainContextSubst` subtable applying `subst_lookup` at index 0."""
    sub: Any = OT_TABLES.ChainContextSubst()
    sub.Format = 3
    sub.BacktrackCoverage = [otl.buildCoverage(list(g), glyph_map) for g in back]
    sub.BacktrackGlyphCount = len(back)
    sub.InputCoverage = [otl.buildCoverage(list(g), glyph_map) for g in inp]
    sub.InputGlyphCount = len(inp)
    sub.LookAheadCoverage = [otl.buildCoverage(list(g), glyph_map) for g in ahead]
    sub.LookAheadGlyphCount = len(ahead)
    rec: Any = OT_TABLES.SubstLookupRecord()
    rec.SequenceIndex, rec.LookupListIndex = 0, subst_lookup
    sub.SubstLookupRecord, sub.SubstCount = [rec], 1
    return sub


def add_tailless(
    face: TTFont,
    office: TTFont,
    shape: Shaper,
    source_name: str,
    source: TTFont,
    factor: float,
    gsub: Any,  # noqa: ANN401
) -> tuple[list[int], list[str]]:
    """Observes and adds tail-less consonant substitutions before below vowels."""
    face_cmap = face.getBestCmap() or {}
    office_cmap = office.getBestCmap() or {}
    source_glyphs = set(source.getGlyphOrder())
    mapping: dict[str, str] = {}
    lines: list[str] = []
    for code, alt_src in TAILLESS:
        if code not in face_cmap or code not in office_cmap or alt_src not in source_glyphs:
            continue
        shaped = shape([code, BELOW_VOWELS[0]])
        if not shaped or shaped[0] == office_cmap[code]:
            continue
        name, line = add_alt_glyph(
            face, office, shaped[0], source_name, source, alt_src, factor, code, BASE_CLASS
        )
        mapping[face_cmap[code]] = name
        lines.append(line)
    if not mapping:
        return [], []
    below = [face_cmap[c] for c in BELOW_VOWELS if c in face_cmap]
    if not below:
        return [], lines
    filter_idx = add_mark_filter_set(face, below)
    single_idx = append_lookup(gsub, otl.buildLookup([otl.buildSingleSubstSubtable(mapping)]))
    glyph_map = face.getReverseGlyphMap(rebuild=True)
    chain = build_chain([], [list(mapping)], [below], single_idx, glyph_map)
    chain_idx = append_lookup(gsub, otl.buildLookup([chain], markFilterSet=filter_idx))
    return [chain_idx], lines


def add_sara_am(face: TTFont, office: TTFont, shape: Shaper, gsub: Any) -> list[int]:  # noqa: ANN401
    """Adds U+0E33 -> [U+0E4D, U+0E32] decomposition when `office` decomposes it."""
    face_cmap = face.getBestCmap() or {}
    office_cmap = office.getBestCmap() or {}
    needed = (SARA_AM, NIKHAHIT, SARA_AA)
    if not all(c in face_cmap and c in office_cmap for c in needed):
        return []
    if shape([SARA_AM]) != [office_cmap[NIKHAHIT], office_cmap[SARA_AA]]:
        return []
    sub = otl.buildMultipleSubstSubtable(
        {face_cmap[SARA_AM]: [face_cmap[NIKHAHIT], face_cmap[SARA_AA]]}
    )
    return [append_lookup(gsub, otl.buildLookup([sub]))]


def add_raised_tones(
    face: TTFont,
    office: TTFont,
    shape: Shaper,
    source_name: str,
    source: TTFont,
    factor: float,
    gsub: Any,  # noqa: ANN401
) -> tuple[list[int], list[str]]:
    """Observes and adds raised tone mark substitutions after above vowels or tone marks."""
    face_cmap = face.getBestCmap() or {}
    office_cmap = office.getBestCmap() or {}
    source_glyphs = set(source.getGlyphOrder())
    mapping: dict[str, str] = {}
    lines: list[str] = []
    for code, alt_src in TONE_MARKS:
        if code not in face_cmap or code not in office_cmap or alt_src not in source_glyphs:
            continue
        shaped = shape([PROBE_CONSONANT, PROBE_ABOVE, code])
        if len(shaped) != 3 or shaped[2] == office_cmap[code]:
            continue
        name, line = add_alt_glyph(
            face, office, shaped[2], source_name, source, alt_src, factor, code, MARK_CLASS
        )
        mapping[face_cmap[code]] = name
        lines.append(line)
    if not mapping:
        return [], []
    back_glyphs = [face_cmap[c] for c in ABOVE_VOWELS if c in face_cmap]
    back_glyphs += list(mapping.keys()) + list(mapping.values())
    single_idx = append_lookup(gsub, otl.buildLookup([otl.buildSingleSubstSubtable(mapping)]))
    glyph_map = face.getReverseGlyphMap(rebuild=True)
    chain = build_chain([back_glyphs], [list(mapping)], [], single_idx, glyph_map)
    chain_idx = append_lookup(gsub, otl.buildLookup([chain]))
    return [chain_idx], lines


def classify_thai_marks(face: TTFont) -> None:
    """Marks mapped Thai combining marks as GDEF class MARK so markFilterSet skips them."""
    cmap = face.getBestCmap() or {}
    classes = ensure_gdef(face).GlyphClassDef.classDefs
    for code in (*BELOW_VOWELS, *ABOVE_VOWELS, *(c for c, _ in TONE_MARKS)):
        if code in cmap:
            classes[cmap[code]] = MARK_CLASS


def apply_thai_forms(
    face: TTFont, office: TTFont, source_name: str, source: TTFont, factor: float
) -> list[str]:
    """Adds observed Thai GSUB forms and their borrowed alternate glyphs to `face`."""
    classify_thai_marks(face)
    gsub = ensure_gsub(face)
    shape = shaper_of(office)
    lookups_a, lines_a = add_tailless(face, office, shape, source_name, source, factor, gsub)
    lookups_b = add_sara_am(face, office, shape, gsub)
    lookups_c, lines_c = add_raised_tones(face, office, shape, source_name, source, factor, gsub)
    attach_thai_ccmp(gsub, [*lookups_a, *lookups_b, *lookups_c])
    return [*lines_a, *lines_c]


def factor_for(factors: str, style: str, name: str) -> float:
    values = factors.split(",")
    if len(values) != len(STYLES):
        raise SystemExit(f"{name}: {len(values)} factors, not one for each of {STYLES}")
    raw = values[STYLES.index(style)]
    if raw in ("-", "none"):
        raise SystemExit(f"{name}: no factor for {style}")
    return float(raw)


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="thai_forms.py")
    parser.add_argument("out")
    parser.add_argument("office")
    parser.add_argument("face")
    parser.add_argument("--font", nargs=3, required=True, metavar=("NAME", "PATTERN", "FACTORS"))
    arguments = parser.parse_args(argv)
    style = style_of(arguments.face)
    name, pattern, factors = arguments.font
    factor = factor_for(factors, style, name)
    face, office, source = (
        TTFont(arguments.face),
        TTFont(arguments.office),
        TTFont(pattern.format(style)),
    )
    lines = apply_thai_forms(face, office, name, source, factor)
    os.makedirs(arguments.out, exist_ok=True)
    target = os.path.join(arguments.out, os.path.basename(arguments.face))
    face.save(target)
    with open(target + ".thai.tsv", "w") as file:
        file.write("".join(line + "\n" for line in lines))
    print(f"{os.path.basename(target)}: {len(lines)} Thai alternate glyphs from {name}")


if __name__ == "__main__":
    main()
