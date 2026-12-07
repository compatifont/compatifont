"""layout_sync.py OUT FACE [--base BASE] [--keep-script TAG]... [--borrowed-script SCRIPT NAME FONT
FACTOR]...: keeps a base font's own OpenType positioning for listed scripts, syncs advances of
unmapped GSUB variants, and merges OpenType shaping tables and unmapped shaping glyphs from
borrowed-script fonts.

Runs after `office_values.py`, `ink_overlap.py`, and `base_places.py` so every mapped glyph has
its final Office advance and final horizontal placement:

- With `--base BASE` and `--keep-script TAG`: syncs unmapped `GSUB` single-substitution and
  ligature variant advances (whose base advance matches their components' base advance) to their
  components' Office advances, centers their outlines across, restores `TAG`'s `GPOS` features
  other than `kern` from `BASE` (with its `GDEF` mark glyph sets), and shifts every `GPOS` anchor
  by each glyph's net horizontal move from `BASE`.
- With `--borrowed-script SCRIPT NAME FONT FACTOR`: adds the unmapped shaping glyphs of `FONT`
  referenced by `SCRIPT`'s `GSUB` and `GPOS` tables, each scaled uniformly by `FACTOR` times the
  face's units per em over `FONT`'s, copies `SCRIPT`'s `GSUB`, scaled `GPOS`, and `GDEF` mark
  classes/sets into the face, syncs unmapped variant advances, shifts every `GPOS` anchor by each
  glyph's net horizontal move from the scaled `FONT`, and writes `FACE.layout-borrowed.tsv` so
  `outline_check.py --borrowed` verifies every added shaping glyph.
"""

import argparse
import copy
import io
import os
import statistics
import sys
import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

import uharfbuzz as hb
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.scaleUpem import ScalerVisitor
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables.otTraverse import dfs_base_table

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from added_glyphs import device_rows, named_widths
from borrowed_glyphs import scaled, units_per_em

OT_TABLES: Any = otTables
HB: Any = hb
GSUB_SINGLE, GSUB_LIGATURE, GSUB_EXTENSION = 1, 4, 7
GPOS_SINGLE, GPOS_PAIR, GPOS_CURSIVE = 1, 2, 3
GPOS_MARK_BASE, GPOS_MARK_LIG, GPOS_MARK_MARK = 4, 5, 6
GPOS_CONTEXT, GPOS_CHAIN, GPOS_EXTENSION = 7, 8, 9
GSUB_CONTEXT, GSUB_CHAIN, GSUB_REVERSE = 5, 6, 8
USE_MARK_FILTERING_SET = 0x0010
GDEF_MARK_SETS_VERSION = 0x00010002


def subtables(lookup: Any, extension_type: int) -> list[Any]:  # noqa: ANN401
    """The lookup's subtables, unwrapping extension subtables when present."""
    if lookup.LookupType == extension_type:
        return [sub.ExtSubTable for sub in lookup.SubTable]
    return list(lookup.SubTable)


def glyph_xmin(font: TTFont, name: str) -> int | None:
    """The left edge `xMin` of glyph `name`, or None if it has no contours."""
    bounds = _glyph_xbounds(font, name)
    return None if bounds is None else bounds[0]


def _glyph_xbounds(font: TTFont, name: str) -> tuple[int, int] | None:
    """The `(xMin, xMax)` of glyph `name`, or None if it has no contours."""
    glyf: Any = font["glyf"]
    if name not in glyf:
        return None
    glyph = glyf[name]
    if glyph.numberOfContours == 0:
        return None
    glyph.recalcBounds(glyf)
    return int(glyph.xMin), int(glyph.xMax)


def _office_target_xmin(
    office: TTFont, code: int | None, upem_ratio: float, face_adv: int, cf_w: int
) -> int | None:
    """Target `xMin` aligning a glyph's ink center to `office`'s ink center for `code`."""
    if code is None:
        return None
    off_g = (office.getBestCmap() or {}).get(code)
    if off_g is None:
        return None
    ob = _glyph_xbounds(office, off_g)
    off_adv = office["hmtx"].metrics[off_g][0]
    if ob is None or off_adv <= 0:
        return None
    target = round((ob[0] + ob[1]) * 0.5 * upem_ratio - cf_w * 0.5)
    if cf_w <= face_adv and ob[0] >= 0 and ob[1] <= off_adv:
        return max(0, min(face_adv - cf_w, target))
    return target


def _fallback_target_xmin(
    sb: tuple[int, int], src_adv: int, scale: float, face_adv: int, cf_w: int
) -> int:
    """Centers `cf_w` inside `face_adv`, preserving `src`'s offset without amplifying skew."""
    room = face_adv - cf_w
    src_lsb = round(sb[0] * scale)
    src_rsb = round((src_adv - sb[1]) * scale)
    offset = round((src_lsb - src_rsb) * 0.5) if src_lsb >= 0 and src_rsb >= 0 else 0
    target = round(room * 0.5) + offset
    return max(0, min(room, target)) if room >= 0 else target


def _balance_borrowed_glyphs(
    face: TTFont,
    src: TTFont,
    scale: float,
    host_to_src: Mapping[str, str],
    office: TTFont | None = None,
) -> None:
    """Centers non-left-overhanging borrowed glyphs on the Office glyph's ink center (or
    symmetrically inside their advance) so narrow or wdth-fitted glyphs never skew to one side."""
    face_hmtx: Any = face["hmtx"].metrics
    src_hmtx: Any = src["hmtx"].metrics
    host_to_code = {g: cp for cp, g in (face.getBestCmap() or {}).items()}
    upem_ratio = units_per_em(face) / units_per_em(office) if office is not None else 1.0
    for host_g, src_g in host_to_src.items():
        face_adv, src_adv = face_hmtx[host_g][0], src_hmtx[src_g][0]
        if face_adv <= 0 or src_adv <= 0:
            continue
        sb, fb = _glyph_xbounds(src, src_g), _glyph_xbounds(face, host_g)
        if sb is None or fb is None or sb[0] < -0.15 * src_adv:
            continue
        cf_w = fb[1] - fb[0]
        target = (
            _office_target_xmin(office, host_to_code.get(host_g), upem_ratio, face_adv, cf_w)
            if office is not None
            else None
        )
        if target is None:
            target = _fallback_target_xmin(sb, src_adv, scale, face_adv, cf_w)
        shift_outline(face, host_g, target - fb[0])


def shift_outline(font: TTFont, name: str, move: int) -> None:
    """Moves glyph `name` sideways by `move` units and updates its left side bearing."""
    if move == 0:
        return
    glyf: Any = font["glyf"]
    glyph = glyf[name]
    if glyph.numberOfContours > 0:
        glyph.coordinates.translate((move, 0))
        glyph.recalcBounds(glyf)
    elif glyph.isComposite():
        for comp in glyph.components:
            comp.x += move
        glyph.recalcBounds(glyf)
    hmtx: Any = font["hmtx"]
    adv, lsb = hmtx.metrics[name]
    hmtx.metrics[name] = (adv, lsb + move)


def _shifted_anchor(anchor: Any, move: int, axis: str = "XCoordinate") -> Any:  # noqa: ANN401
    if anchor is None or move == 0:
        return anchor
    copied = copy.copy(anchor)
    setattr(copied, axis, getattr(copied, axis) + move)
    return copied


def _shift_mark_records(
    glyphs: Sequence[str], records: Sequence[Any], shifts: Mapping[str, int], axis: str
) -> None:
    for glyph, record in zip(glyphs, records, strict=True):
        move = shifts.get(glyph, 0)
        if move:
            record.MarkAnchor = _shifted_anchor(record.MarkAnchor, move, axis)


def _shift_anchor_lists(
    glyphs: Sequence[str], records: Sequence[Any], attr: str, shifts: Mapping[str, int], axis: str
) -> None:
    for glyph, record in zip(glyphs, records, strict=True):
        move = shifts.get(glyph, 0)
        if move:
            anchors = getattr(record, attr)
            setattr(record, attr, [_shifted_anchor(a, move, axis) for a in anchors])


def _shift_ligature_subtable(subtable: Any, shifts: Mapping[str, int], axis: str) -> None:  # noqa: ANN401
    _shift_mark_records(subtable.MarkCoverage.glyphs, subtable.MarkArray.MarkRecord, shifts, axis)
    attaches = subtable.LigatureArray.LigatureAttach
    for glyph, attach in zip(subtable.LigatureCoverage.glyphs, attaches, strict=True):
        move = shifts.get(glyph, 0)
        if move:
            for comp in attach.ComponentRecord:
                comp.LigatureAnchor = [_shifted_anchor(a, move, axis) for a in comp.LigatureAnchor]


def _shift_cursive_subtable(subtable: Any, shifts: Mapping[str, int], axis: str) -> None:  # noqa: ANN401
    for glyph, rec in zip(subtable.Coverage.glyphs, subtable.EntryExitRecord, strict=True):
        move = shifts.get(glyph, 0)
        if move:
            rec.EntryAnchor = _shifted_anchor(rec.EntryAnchor, move, axis)
            rec.ExitAnchor = _shifted_anchor(rec.ExitAnchor, move, axis)


def _shift_subtable_anchors(
    ltype: int,
    sub: Any,  # noqa: ANN401
    shifts: Mapping[str, int],
    axis: str,
) -> None:
    if ltype == GPOS_MARK_BASE:
        _shift_mark_records(sub.MarkCoverage.glyphs, sub.MarkArray.MarkRecord, shifts, axis)
        _shift_anchor_lists(
            sub.BaseCoverage.glyphs, sub.BaseArray.BaseRecord, "BaseAnchor", shifts, axis
        )
    elif ltype == GPOS_MARK_MARK:
        _shift_mark_records(sub.Mark1Coverage.glyphs, sub.Mark1Array.MarkRecord, shifts, axis)
        _shift_anchor_lists(
            sub.Mark2Coverage.glyphs, sub.Mark2Array.Mark2Record, "Mark2Anchor", shifts, axis
        )
    elif ltype == GPOS_MARK_LIG:
        _shift_ligature_subtable(sub, shifts, axis)
    elif ltype == GPOS_CURSIVE:
        _shift_cursive_subtable(sub, shifts, axis)


def shift_anchors(
    lookups: Sequence[Any], shifts: Mapping[str, int], axis: str = "XCoordinate"
) -> None:
    """Shifts every GPOS anchor in `lookups` along `axis` by each glyph's entry in `shifts`."""
    for lookup in lookups:
        subs = subtables(lookup, GPOS_EXTENSION)
        if not subs:
            continue
        ltype = subs[0].LookupType if lookup.LookupType == GPOS_EXTENSION else lookup.LookupType
        for sub in subs:
            _shift_subtable_anchors(ltype, sub, shifts, axis)


def _close(value: int, expected: int) -> bool:
    return expected > 0 and abs(value - expected) <= max(2, round(0.05 * expected))


def _single_targets(
    sub: Any,  # noqa: ANN401
    face_adv: Mapping[str, int],
    ref_adv: Mapping[str, int],
    candidates: set[str],
    targets: dict[str, int],
) -> None:
    for src, dst in sub.mapping.items():
        if dst in candidates and src not in candidates and dst not in targets:
            if _close(ref_adv.get(dst, 0), ref_adv.get(src, 0)) and src in face_adv:
                targets[dst] = face_adv[src]


def _ligature_targets(
    sub: Any,  # noqa: ANN401
    face_adv: Mapping[str, int],
    ref_adv: Mapping[str, int],
    candidates: set[str],
    targets: dict[str, int],
) -> None:
    for first, ligs in sub.ligatures.items():
        for lig in ligs:
            dst = lig.LigGlyph
            comps = [first, *lig.Component]
            if dst not in candidates or dst in targets or any(c in candidates for c in comps):
                continue
            ref_sum = sum(ref_adv.get(c, 0) for c in comps)
            if _close(ref_adv.get(dst, 0), ref_sum) and all(c in face_adv for c in comps):
                targets[dst] = sum(face_adv[c] for c in comps)


def _collect_variant_targets(
    gsub_table: Any,  # noqa: ANN401
    face_adv: Mapping[str, int],
    ref_advances: Mapping[str, int],
    candidates: set[str],
) -> dict[str, int]:
    targets: dict[str, int] = {}
    for lookup in gsub_table.LookupList.Lookup if gsub_table.LookupList else []:
        subs = subtables(lookup, GSUB_EXTENSION)
        if not subs:
            continue
        ltype = subs[0].LookupType if lookup.LookupType == GSUB_EXTENSION else lookup.LookupType
        for sub in subs:
            if ltype == GSUB_SINGLE:
                _single_targets(sub, face_adv, ref_advances, candidates, targets)
            elif ltype == GSUB_LIGATURE:
                _ligature_targets(sub, face_adv, ref_advances, candidates, targets)
    return targets


def sync_variant_advances(
    face: TTFont, ref_advances: Mapping[str, int], candidates: set[str]
) -> dict[str, int]:
    """Sets each unmapped GSUB variant's advance to its mapped components' Office advances when its
    reference advance matches theirs, centering its outline across; returns horizontal moves."""
    if "GSUB" not in face or not candidates:
        return {}
    hmtx: Any = face["hmtx"]
    face_adv = {name: int(adv) for name, (adv, _) in hmtx.metrics.items()}
    targets = _collect_variant_targets(face["GSUB"].table, face_adv, ref_advances, candidates)
    moves: dict[str, int] = {}
    for name, new_adv in targets.items():
        old_adv, lsb = hmtx.metrics[name]
        if new_adv == old_adv:
            continue
        move = (new_adv - old_adv) // 2
        hmtx.metrics[name] = (new_adv, lsb)
        shift_outline(face, name, move)
        device_rows(face, name, new_adv)
        moves[name] = move
    return moves


def _script_record(table: Any, tag: str) -> Any | None:  # noqa: ANN401
    padded = tag.ljust(4)
    if not table.ScriptList:
        return None
    for record in table.ScriptList.ScriptRecord:
        if record.ScriptTag == padded:
            return record
    return None


def _lang_systems(script: Any) -> list[Any]:  # noqa: ANN401
    systems = [script.DefaultLangSys] if script.DefaultLangSys is not None else []
    systems.extend(rec.LangSys for rec in script.LangSysRecord)
    return systems


def _nested_lookup_indices(lookup: Any) -> list[int]:  # noqa: ANN401
    found: list[int] = []
    for path in dfs_base_table(lookup):
        node = path[-1].value
        idx = getattr(node, "LookupListIndex", None)
        if isinstance(idx, int):
            found.append(idx)
    return found


def _reachable_lookups(table: Any, feature_indices: Iterable[int]) -> list[int]:  # noqa: ANN401
    waiting: list[int] = []
    for fi in feature_indices:
        waiting.extend(table.FeatureList.FeatureRecord[fi].Feature.LookupListIndex)
    seen: set[int] = set()
    while waiting:
        idx = waiting.pop()
        if idx in seen:
            continue
        seen.add(idx)
        waiting.extend(_nested_lookup_indices(table.LookupList.Lookup[idx]))
    return sorted(seen)


def _children(value: Any) -> Iterable[Any]:  # noqa: ANN401
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return (*value.keys(), *value.values())
    if hasattr(value, "__dict__"):
        return vars(value).values()
    return ()


def _collect_strings(value: Any, valid: set[str], out: set[str]) -> None:  # noqa: ANN401
    if isinstance(value, str):
        if value in valid:
            out.add(value)
        return
    for child in _children(value):
        _collect_strings(child, valid, out)


def referenced_glyphs(lookups: Sequence[Any], valid: set[str]) -> set[str]:
    """Every glyph name in `valid` referenced anywhere inside `lookups`."""
    found: set[str] = set()
    for lookup in lookups:
        for path in dfs_base_table(lookup):
            for attr_val in vars(path[-1].value).values():
                _collect_strings(attr_val, valid, found)
    return found


def _remap_lookups(
    lookups: Sequence[Any],
    index_map: Mapping[int, int],
    mfs_map: Mapping[int, int],
    mac_map: Mapping[int, int] | None = None,
) -> None:
    for lookup in lookups:
        if lookup.LookupFlag & USE_MARK_FILTERING_SET and mfs_map:
            lookup.MarkFilteringSet = mfs_map[lookup.MarkFilteringSet]
        elif mac_map and (mac := lookup.LookupFlag >> 8) and mac in mac_map:
            lookup.LookupFlag = (lookup.LookupFlag & 0x00FF) | USE_MARK_FILTERING_SET
            lookup.MarkFilteringSet = mac_map[mac]
        for path in dfs_base_table(lookup):
            node: Any = path[-1].value
            idx = getattr(node, "LookupListIndex", None)
            if isinstance(idx, int) and idx in index_map:
                node.LookupListIndex = index_map[idx]


def _ensure_gdef(face: TTFont, need_mark_sets: bool) -> Any:  # noqa: ANN401
    if "GDEF" not in face:
        gdef: Any = newTable("GDEF")
        gdef.table = OT_TABLES.GDEF()
        gdef.table.Version = GDEF_MARK_SETS_VERSION if need_mark_sets else 0x00010000
        gdef.table.GlyphClassDef = OT_TABLES.GlyphClassDef()
        gdef.table.GlyphClassDef.classDefs = {}
        gdef.table.AttachList = None
        gdef.table.LigCaretList = None
        gdef.table.MarkAttachClassDef = None
        gdef.table.MarkGlyphSetsDef = None
        face["GDEF"] = gdef
    table: Any = face["GDEF"].table
    if table.GlyphClassDef is None:
        table.GlyphClassDef = OT_TABLES.GlyphClassDef()
        table.GlyphClassDef.classDefs = {}
    if need_mark_sets and table.Version < GDEF_MARK_SETS_VERSION:
        table.Version = GDEF_MARK_SETS_VERSION
    return table


def _append_mark_set(dst: Any, glyphs: Sequence[str]) -> int:  # noqa: ANN401
    if dst.MarkGlyphSetsDef is None:
        dst.MarkGlyphSetsDef = OT_TABLES.MarkGlyphSetsDef()
        dst.MarkGlyphSetsDef.MarkSetTableFormat = 1
        dst.MarkGlyphSetsDef.Coverage = []
    index = len(dst.MarkGlyphSetsDef.Coverage)
    cov = OT_TABLES.Coverage()
    cov.glyphs = list(glyphs)
    dst.MarkGlyphSetsDef.Coverage.append(cov)
    dst.MarkGlyphSetsDef.MarkSetCount = len(dst.MarkGlyphSetsDef.Coverage)
    return index


def _promote_mark_attach_classes(
    dst: Any,  # noqa: ANN401
    src_gdef: Any,  # noqa: ANN401
    valid: set[str],
) -> dict[int, int]:
    mac_def = getattr(src_gdef, "MarkAttachClassDef", None)
    if mac_def is None or not mac_def.classDefs:
        return {}
    by_class: dict[int, list[str]] = {}
    for glyph, cls in mac_def.classDefs.items():
        if cls > 0 and glyph in valid:
            by_class.setdefault(cls, []).append(glyph)
    return {
        cls: _append_mark_set(dst, sorted(members)) for cls, members in sorted(by_class.items())
    }


def merge_gdef(
    face: TTFont,
    src_gdef: Any | None,  # noqa: ANN401
    glyphs: set[str],
) -> tuple[dict[int, int], dict[int, int]]:
    """Merges `src_gdef` glyph classes for `glyphs`, mark glyph sets, and mark attachment classes
    (promoted to mark glyph sets to avoid cross-script collisions) into `face["GDEF"]`; returns
    `(mfs_map, mac_to_mfs_map)`."""
    if src_gdef is None:
        return {}, {}
    src_sets = getattr(src_gdef, "MarkGlyphSetsDef", None)
    src_mac = getattr(src_gdef, "MarkAttachClassDef", None)
    need_sets = bool(
        (src_sets is not None and src_sets.Coverage) or (src_mac is not None and src_mac.classDefs)
    )
    dst = _ensure_gdef(face, need_sets)
    if src_gdef.GlyphClassDef is not None:
        for glyph, cls in src_gdef.GlyphClassDef.classDefs.items():
            if glyph in glyphs and glyph not in dst.GlyphClassDef.classDefs:
                dst.GlyphClassDef.classDefs[glyph] = cls
    valid = set(face.getGlyphOrder())
    mfs_map: dict[int, int] = {}
    if src_sets is not None and src_sets.Coverage:
        for i, cov in enumerate(src_sets.Coverage):
            mfs_map[i] = _append_mark_set(dst, [g for g in cov.glyphs if g in valid])
    mac_map = _promote_mark_attach_classes(dst, src_gdef, valid)
    return mfs_map, mac_map


def _ensure_ot_table(face: TTFont, tag: str) -> Any:  # noqa: ANN401
    if tag not in face:
        wrapper: Any = newTable(tag)
        table = getattr(OT_TABLES, tag)()
        table.Version = 0x00010000
        table.ScriptList = OT_TABLES.ScriptList()
        table.ScriptList.ScriptRecord = []
        table.ScriptList.ScriptCount = 0
        table.FeatureList = OT_TABLES.FeatureList()
        table.FeatureList.FeatureRecord = []
        table.FeatureList.FeatureCount = 0
        table.LookupList = OT_TABLES.LookupList()
        table.LookupList.Lookup = []
        table.LookupList.LookupCount = 0
        wrapper.table = table
        face[tag] = wrapper
    entry: Any = face[tag]
    return entry.table


def _script_feature_indices(
    src_table: Any,  # noqa: ANN401
    src_script: Any,  # noqa: ANN401
    skip: frozenset[str],
) -> list[int]:
    indices = {fi for sys_ in _lang_systems(src_script) for fi in sys_.FeatureIndex}
    records = src_table.FeatureList.FeatureRecord
    return sorted(fi for fi in indices if records[fi].FeatureTag not in skip)


def _copy_features(
    dst_table: Any,  # noqa: ANN401
    src_table: Any,  # noqa: ANN401
    feat_indices: Sequence[int],
    lookup_map: Mapping[int, int],
) -> dict[int, int]:
    feat_map: dict[int, int] = {}
    dst_records = dst_table.FeatureList.FeatureRecord
    for fi in feat_indices:
        src_rec = src_table.FeatureList.FeatureRecord[fi]
        rec: Any = OT_TABLES.FeatureRecord()
        rec.FeatureTag = src_rec.FeatureTag
        rec.Feature = OT_TABLES.Feature()
        rec.Feature.FeatureParams = None
        rec.Feature.LookupListIndex = [lookup_map[i] for i in src_rec.Feature.LookupListIndex]
        rec.Feature.LookupCount = len(rec.Feature.LookupListIndex)
        feat_map[fi] = len(dst_records)
        dst_records.append(rec)
    dst_table.FeatureList.FeatureCount = len(dst_records)
    return feat_map


def _preserved_features(
    dst_table: Any,  # noqa: ANN401
    tag: str,
    keep_features: frozenset[str],
) -> list[int]:
    existing = _script_record(dst_table, tag)
    if existing is None or not keep_features or existing.Script.DefaultLangSys is None:
        return []
    records = dst_table.FeatureList.FeatureRecord
    return [
        fi
        for fi in existing.Script.DefaultLangSys.FeatureIndex
        if records[fi].FeatureTag in keep_features
    ]


def _build_lang_sys(
    src_sys: Any,  # noqa: ANN401
    feat_map: Mapping[int, int],
    preserved: Sequence[int],
) -> Any:  # noqa: ANN401
    new_sys: Any = OT_TABLES.LangSys()
    new_sys.LookupOrder = None
    new_sys.ReqFeatureIndex = 0xFFFF
    indices = [*preserved, *(feat_map[fi] for fi in src_sys.FeatureIndex if fi in feat_map)]
    new_sys.FeatureIndex = indices
    new_sys.FeatureCount = len(indices)
    return new_sys


def _install_script(
    dst_table: Any,  # noqa: ANN401
    tag: str,
    src_script: Any,  # noqa: ANN401
    feat_map: Mapping[int, int],
    preserved: Sequence[int],
) -> None:
    padded = tag.ljust(4)
    new_script: Any = OT_TABLES.Script()
    new_script.DefaultLangSys = (
        _build_lang_sys(src_script.DefaultLangSys, feat_map, preserved)
        if src_script.DefaultLangSys is not None
        else None
    )
    new_script.LangSysRecord = []
    for lrec in src_script.LangSysRecord:
        copied: Any = OT_TABLES.LangSysRecord()
        copied.LangSysTag = lrec.LangSysTag
        copied.LangSys = _build_lang_sys(lrec.LangSys, feat_map, preserved)
        new_script.LangSysRecord.append(copied)
    new_script.LangSysCount = len(new_script.LangSysRecord)
    existing = _script_record(dst_table, padded)
    if existing is not None:
        existing.Script = new_script
        return
    rec: Any = OT_TABLES.ScriptRecord()
    rec.ScriptTag = padded
    rec.Script = new_script
    dst_table.ScriptList.ScriptRecord.append(rec)
    dst_table.ScriptList.ScriptRecord.sort(key=lambda r: r.ScriptTag)
    dst_table.ScriptList.ScriptCount = len(dst_table.ScriptList.ScriptRecord)


def merge_ot_script(
    face: TTFont,
    src_table: Any,  # noqa: ANN401
    table_tag: str,
    script_tag: str,
    mfs_map: Mapping[int, int],
    keep_features: frozenset[str] = frozenset(),
    mac_map: Mapping[int, int] | None = None,
) -> list[Any]:
    """Copies `script_tag`'s lookups and features from `src_table` into `face[table_tag]`,
    preserving any existing `keep_features` on `script_tag`; returns the copied lookups."""
    src_rec = _script_record(src_table, script_tag)
    if src_rec is None:
        return []
    feat_indices = _script_feature_indices(src_table, src_rec.Script, keep_features)
    lookup_indices = _reachable_lookups(src_table, feat_indices)
    dst_table = _ensure_ot_table(face, table_tag)
    offset = len(dst_table.LookupList.Lookup)
    lookup_map = {old: offset + pos for pos, old in enumerate(lookup_indices)}
    copied = [copy.deepcopy(src_table.LookupList.Lookup[i]) for i in lookup_indices]
    _remap_lookups(copied, lookup_map, mfs_map, mac_map)
    dst_table.LookupList.Lookup.extend(copied)
    dst_table.LookupList.LookupCount = len(dst_table.LookupList.Lookup)
    feat_map = _copy_features(dst_table, src_table, feat_indices, lookup_map)
    preserved = _preserved_features(dst_table, script_tag, keep_features)
    _install_script(dst_table, script_tag, src_rec.Script, feat_map, preserved)
    return copied


def _base_shifts(face: TTFont, base: TTFont) -> dict[str, int]:
    shifts: dict[str, int] = {}
    for name in base.getGlyphOrder():
        base_x = glyph_xmin(base, name)
        face_x = glyph_xmin(face, name)
        if base_x is not None and face_x is not None and face_x != base_x:
            shifts[name] = face_x - base_x
    return shifts


def restore_base_scripts(face: TTFont, base: TTFont, scripts: Sequence[str]) -> tuple[int, int]:
    """Syncs unmapped base GSUB variant advances and restores `scripts`'s GPOS positioning from
    `base`, shifting anchors by each glyph's net horizontal move."""
    base_mapped = set((base.getBestCmap() or {}).values())
    base_hmtx: Any = base["hmtx"]
    base_adv = {name: int(adv) for name, (adv, _) in base_hmtx.metrics.items()}
    unmapped = {g for g in base.getGlyphOrder() if g not in base_mapped and g != ".notdef"}
    moved_variants = sync_variant_advances(face, base_adv, unmapped)
    shifts = _base_shifts(face, base)
    base_gdef = base["GDEF"].table if "GDEF" in base else None
    mfs_map, mac_map = merge_gdef(face, base_gdef, set(base.getGlyphOrder()))
    restored = 0
    if "GPOS" in base:
        base_gpos: Any = base["GPOS"].table
        for tag in scripts:
            lookups = merge_ot_script(
                face, base_gpos, "GPOS", tag, mfs_map, frozenset({"kern"}), mac_map
            )
            shift_anchors(lookups, shifts)
            restored += len(lookups)
    return len(moved_variants), restored


def _unique_name(prefix: str, glyph: str, taken: set[str]) -> str:
    candidate = f"{prefix}_{glyph}"
    index = 1
    while candidate in taken:
        candidate = f"{prefix}_{glyph}.{index}"
        index += 1
    taken.add(candidate)
    return candidate


def _remapped_order(
    face: TTFont, src: TTFont, prefix: str
) -> tuple[list[str], dict[str, str], dict[str, str]]:
    """Maps each glyph of `src` to its host glyph name in `face` (if mapped via shared cmap) or a
    fresh prefixed name; returns `(new_order, host_to_src_new, host_to_src_mapped)`."""
    face_cmap = face.getBestCmap() or {}
    src_cmap = src.getBestCmap() or {}
    src_to_host: dict[str, str] = {}
    used_hosts: set[str] = set()
    for code, src_g in sorted(src_cmap.items()):
        host_g = face_cmap.get(code)
        if host_g is not None and src_g not in src_to_host and host_g not in used_hosts:
            src_to_host[src_g] = host_g
            used_hosts.add(host_g)
    taken = set(face.getGlyphOrder())
    new_order: list[str] = []
    host_to_src_new: dict[str, str] = {}
    host_to_src_mapped: dict[str, str] = {}
    for src_g in src.getGlyphOrder():
        if src_g in src_to_host:
            host_g = src_to_host[src_g]
            host_to_src_mapped[host_g] = src_g
        else:
            host_g = _unique_name(prefix, src_g, taken)
            host_to_src_new[host_g] = src_g
        new_order.append(host_g)
    return new_order, host_to_src_new, host_to_src_mapped


def _script_referenced(src_ot: TTFont, script_tag: str, valid: set[str]) -> set[str]:
    found: set[str] = set()
    for tag in ("GSUB", "GPOS"):
        if tag not in src_ot:
            continue
        table: Any = src_ot[tag].table
        rec = _script_record(table, script_tag)
        if rec is None:
            continue
        feats = _script_feature_indices(table, rec.Script, frozenset())
        lookups = [table.LookupList.Lookup[i] for i in _reachable_lookups(table, feats)]
        found.update(referenced_glyphs(lookups, valid))
    return found


def _add_borrowed_glyphs(
    face: TTFont,
    src: TTFont,
    scale: float,
    new_order: Sequence[str],
    host_to_src_new: Mapping[str, str],
    needed: set[str],
    rise: int = 0,
) -> list[str]:
    glyf: Any = face["glyf"]
    hmtx: Any = face["hmtx"]
    src_hmtx: Any = src["hmtx"]
    named_widths(face)
    added: list[str] = []
    for host_g in new_order:
        if host_g not in needed or host_g not in host_to_src_new:
            continue
        src_g = host_to_src_new[host_g]
        glyph = scaled(src, src_g, scale)
        if rise and glyph.numberOfContours > 0:
            glyph.coordinates.translate((0, rise))
        glyph.recalcBounds(glyf)
        adv = round(src_hmtx.metrics[src_g][0] * scale)
        lsb = int(glyph.xMin) if glyph.numberOfContours else 0
        glyf.glyphs[host_g] = glyph
        hmtx.metrics[host_g] = (adv, lsb)
        device_rows(face, host_g, adv)
        added.append(host_g)
    order = [*face.getGlyphOrder(), *added]
    face.setGlyphOrder(order)
    glyf.setGlyphOrder(order)
    return added


def _borrowed_shifts(
    face: TTFont,
    src: TTFont,
    scale: float,
    host_to_src_mapped: Mapping[str, str],
    extra_moves: Mapping[str, int],
) -> dict[str, int]:
    glyf: Any = face["glyf"]
    shifts = dict(extra_moves)
    for host_g, src_g in host_to_src_mapped.items():
        face_x = glyph_xmin(face, host_g)
        if face_x is None:
            continue
        scaled_g = scaled(src, src_g, scale)
        if scaled_g.numberOfContours == 0:
            continue
        scaled_g.recalcBounds(glyf)
        diff = face_x - int(scaled_g.xMin)
        if diff:
            shifts[host_g] = diff
    return shifts


def _sort_pair(cov: Any, items: list[Any], gmap: Mapping[str, int]) -> None:  # noqa: ANN401
    if not cov or not cov.glyphs:
        return
    paired = sorted(zip(cov.glyphs, items, strict=True), key=lambda pair: gmap[pair[0]])
    cov.glyphs = [g for g, _ in paired]
    items[:] = [item for _, item in paired]


def _sort_cov(cov: Any, gmap: Mapping[str, int]) -> None:  # noqa: ANN401
    if isinstance(cov, list):
        for item in cov:
            _sort_cov(item, gmap)
    elif cov is not None and cov.glyphs:
        cov.glyphs.sort(key=lambda g: gmap[g])


def _sort_cov_lists(sub: Any, gmap: Mapping[str, int]) -> None:  # noqa: ANN401
    for attr in ("BacktrackCoverage", "InputCoverage", "LookAheadCoverage"):
        for cov in getattr(sub, attr, None) or []:
            _sort_cov(cov, gmap)


def _sort_gsub_subtable(
    ltype: int,
    sub: Any,  # noqa: ANN401
    gmap: Mapping[str, int],
) -> None:
    if ltype == GSUB_CONTEXT and sub.Format == 1:
        _sort_pair(sub.Coverage, sub.SubRuleSet, gmap)
    elif ltype == GSUB_CHAIN and sub.Format == 1:
        _sort_pair(sub.Coverage, sub.ChainSubRuleSet, gmap)
    elif ltype == GSUB_REVERSE and sub.Format == 1:
        _sort_pair(sub.Coverage, sub.Substitute, gmap)
    elif ltype in (GSUB_CONTEXT, GSUB_CHAIN) and sub.Format in (2, 3):
        _sort_cov(getattr(sub, "Coverage", None), gmap)
    _sort_cov_lists(sub, gmap)


def _sort_gpos_subtable(
    ltype: int,
    sub: Any,  # noqa: ANN401
    gmap: Mapping[str, int],
) -> None:
    if ltype == GPOS_SINGLE and sub.Format == 1:
        _sort_cov(sub.Coverage, gmap)
    elif ltype == GPOS_SINGLE and sub.Format == 2:
        _sort_pair(sub.Coverage, sub.Value, gmap)
    elif ltype == GPOS_PAIR and sub.Format == 1:
        _sort_pair(sub.Coverage, sub.PairSet, gmap)
        for pset in sub.PairSet:
            pset.PairValueRecord.sort(key=lambda rec: gmap[rec.SecondGlyph])
    elif ltype == GPOS_PAIR and sub.Format == 2:
        _sort_cov(sub.Coverage, gmap)
    elif ltype == GPOS_CURSIVE:
        _sort_pair(sub.Coverage, sub.EntryExitRecord, gmap)
    else:
        _sort_gpos_mark_or_ctx(ltype, sub, gmap)


def _sort_gpos_mark_or_ctx(
    ltype: int,
    sub: Any,  # noqa: ANN401
    gmap: Mapping[str, int],
) -> None:
    if ltype == GPOS_MARK_BASE:
        _sort_pair(sub.MarkCoverage, sub.MarkArray.MarkRecord, gmap)
        _sort_pair(sub.BaseCoverage, sub.BaseArray.BaseRecord, gmap)
    elif ltype == GPOS_MARK_LIG:
        _sort_pair(sub.MarkCoverage, sub.MarkArray.MarkRecord, gmap)
        _sort_pair(sub.LigatureCoverage, sub.LigatureArray.LigatureAttach, gmap)
    elif ltype == GPOS_MARK_MARK:
        _sort_pair(sub.Mark1Coverage, sub.Mark1Array.MarkRecord, gmap)
        _sort_pair(sub.Mark2Coverage, sub.Mark2Array.Mark2Record, gmap)
    elif ltype == GPOS_CONTEXT and sub.Format == 1:
        _sort_pair(sub.Coverage, sub.PosRuleSet, gmap)
    elif ltype == GPOS_CHAIN and sub.Format == 1:
        _sort_pair(sub.Coverage, sub.ChainPosRuleSet, gmap)
    elif ltype in (GPOS_CONTEXT, GPOS_CHAIN):
        _sort_cov(getattr(sub, "Coverage", None), gmap)
        _sort_cov_lists(sub, gmap)


def sort_ot_tables(face: TTFont) -> None:
    """Sorts every Coverage (with its parallel arrays) and PairValueRecord by `face`'s glyph IDs."""
    gmap = face.getReverseGlyphMap()
    if "GDEF" in face:
        mgs = getattr(face["GDEF"].table, "MarkGlyphSetsDef", None)
        for cov in mgs.Coverage if mgs is not None else []:
            _sort_cov(cov, gmap)
    for tag, ext, sorter in (
        ("GSUB", GSUB_EXTENSION, _sort_gsub_subtable),
        ("GPOS", GPOS_EXTENSION, _sort_gpos_subtable),
    ):
        if tag not in face or not face[tag].table.LookupList:
            continue
        for lookup in face[tag].table.LookupList.Lookup:
            subs = subtables(lookup, ext)
            if not subs:
                continue
            ltype = subs[0].LookupType if lookup.LookupType == ext else lookup.LookupType
            for sub in subs:
                sorter(ltype, sub, gmap)


def _script_probes(codes: Iterable[int]) -> list[str]:
    """Deterministic cluster probes (C+mark, C+virama, C1+virama+C2, C1+virama+ZWJ+C2) for a
    script's shared mapped characters."""
    ordered = sorted(codes)
    letters = [chr(cp) for cp in ordered if unicodedata.category(chr(cp)) == "Lo"]
    viramas = [chr(cp) for cp in ordered if unicodedata.combining(chr(cp)) == 9]
    marks = [chr(cp) for cp in ordered if unicodedata.category(chr(cp)) in ("Mc", "Mn")]
    mc_marks = [chr(cp) for cp in ordered if unicodedata.category(chr(cp)) == "Mc"]
    probes = [c + m for c in letters for m in marks]
    for v in viramas:
        probes.extend(c + v for c in letters)
        probes.extend(c1 + v + c2 for c1 in letters for c2 in letters)
        probes.extend(c1 + v + "\u200d" + c2 for c1 in letters[:12] for c2 in letters[:12])
        probes.extend(c + v + c + m for c in letters for m in mc_marks)
    return probes


def _hb_shape(font: Any, text: str) -> tuple[int, list[tuple[int, int]]]:  # noqa: ANN401
    buf = HB.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    HB.shape(font, buf)
    pairs = [
        (i.codepoint, p.x_advance)
        for i, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)
    ]
    return sum(adv for _, adv in pairs), pairs


def _collect_shaped_obs(
    off_hb: Any,  # noqa: ANN401
    cf_hb: Any,  # noqa: ANN401
    upem_ratio: float,
    probes: Sequence[str],
    gorder: Sequence[str],
    hmtx: Mapping[str, tuple[int, int]],
    candidates: set[str],
    solved: Mapping[str, int],
) -> dict[str, list[int]]:
    obs: dict[str, list[int]] = {}
    for text in probes:
        w_off_raw, _ = _hb_shape(off_hb, text)
        _, cf_pairs = _hb_shape(cf_hb, text)
        gnames = [gorder[gid] for gid, _ in cf_pairs]
        unknowns = [(i, g) for i, g in enumerate(gnames) if g in candidates and g not in solved]
        if len(unknowns) > 1:
            pos_unknowns = [(i, g) for i, g in unknowns if hmtx[g][0] > 0]
            if len(pos_unknowns) == 1:
                unknowns = pos_unknowns
        if len(unknowns) != 1:
            continue
        idx, target_g = unknowns[0]
        w_off = round(w_off_raw * upem_ratio)
        other_w = sum(
            solved[g] + (cf_pairs[i][1] - hmtx[g][0]) if g in solved else cf_pairs[i][1]
            for i, g in enumerate(gnames)
            if i != idx
        )
        gpos_adj = cf_pairs[idx][1] - hmtx[target_g][0]
        obs.setdefault(target_g, []).append(w_off - other_w - gpos_adj)
    return obs


def _clamp_shaped_advance(old_adv: int, median_adv: int) -> int:
    if old_adv > 0:
        lo = max(1, round(old_adv * 0.45))
        hi = max(round(old_adv * 2.5), old_adv + 700)
        return max(lo, min(hi, median_adv))
    if median_adv > 80:
        return min(median_adv, 1400)
    return 0


def _apply_shaped_advances(
    face: TTFont,
    solved: Mapping[str, int],
    extra_moves: dict[str, int],
) -> int:
    hmtx: Any = face["hmtx"].metrics
    moved: dict[str, int] = {}
    changed = 0
    for glyph, new_adv in sorted(solved.items()):
        old_adv, lsb = hmtx[glyph]
        if new_adv == old_adv:
            continue
        hmtx[glyph] = (new_adv, lsb)
        changed += 1
        xmin = glyph_xmin(face, glyph)
        if old_adv > 0 and xmin is not None and xmin >= 0:
            delta = (new_adv - old_adv) // 2
            if delta:
                shift_outline(face, glyph, delta)
                extra_moves[glyph] = extra_moves.get(glyph, 0) + delta
                moved[glyph] = delta
    if moved and "GPOS" in face and face["GPOS"].table.LookupList:
        shift_anchors(face["GPOS"].table.LookupList.Lookup, moved)
    return changed


def sync_shaped_advances(
    face: TTFont,
    office_path: str,
    script_code_groups: Sequence[set[int]],
    added: set[str],
    extra_moves: dict[str, int],
) -> int:
    """Syncs unmapped borrowed GSUB glyph advances by shaping each script's clusters through
    HarfBuzz on both `office_path` and `face`."""
    if not added or not script_code_groups:
        return 0
    office_tt = TTFont(office_path, lazy=True)
    shared_cmap = set(face.getBestCmap() or {}) & set(office_tt.getBestCmap() or {})
    probes = [p for group in script_code_groups for p in _script_probes(group & shared_cmap)]
    if not probes:
        return 0
    buf = io.BytesIO()
    face.save(buf)
    cf_hb_face = HB.Face(buf.getvalue(), 0)
    off_hb_face = HB.Face(HB.Blob.from_file_path(office_path), 0)
    cf_hb, off_hb = HB.Font(cf_hb_face), HB.Font(off_hb_face)
    upem_ratio = cf_hb_face.upem / off_hb_face.upem
    hmtx: Any = face["hmtx"].metrics
    candidates = set(added)
    gorder = face.getGlyphOrder()
    solved: dict[str, int] = {}
    for _ in range(3):
        obs = _collect_shaped_obs(
            off_hb, cf_hb, upem_ratio, probes, gorder, hmtx, candidates, solved
        )
        added_any = False
        for glyph, vals in sorted(obs.items()):
            solved[glyph] = _clamp_shaped_advance(hmtx[glyph][0], round(statistics.median(vals)))
            added_any = True
        if not added_any:
            break
    return _apply_shaped_advances(face, solved, extra_moves)


def merge_borrowed_script(
    face: TTFont,
    script_tag: str,
    name: str,
    src_path: str,
    factor: float,
    office: TTFont | None = None,
    rise: int = 0,
) -> tuple[list[tuple[str, str, str, float, int]], dict[str, int], set[int]]:
    """Merges `script_tag`'s unmapped glyphs, GSUB, scaled GPOS, and GDEF from `src_path` into
    `face`; returns `(records, extra_moves, mapped_codes)`."""
    src = TTFont(src_path)
    src_ot = TTFont(src_path, lazy=True)
    scale = factor * units_per_em(face) / units_per_em(src)
    new_order, host_to_src_new, host_to_src_mapped = _remapped_order(face, src, script_tag.strip())
    src_ot.setGlyphOrder(new_order)
    for tag in ("GDEF", "GSUB", "GPOS"):
        if tag in src_ot:
            entry: Any = src_ot[tag]
            entry.table.ensureDecompiled(recurse=True)
    needed = _script_referenced(src_ot, script_tag, set(host_to_src_new))
    added = _add_borrowed_glyphs(face, src, scale, new_order, host_to_src_new, needed, rise)
    _balance_borrowed_glyphs(face, src, scale, host_to_src_mapped, office)
    src_gdef = src_ot["GDEF"].table if "GDEF" in src_ot else None
    mfs_map, mac_map = merge_gdef(face, src_gdef, set(added) | set(host_to_src_mapped))
    if "GSUB" in src_ot:
        merge_ot_script(face, src_ot["GSUB"].table, "GSUB", script_tag, mfs_map, mac_map=mac_map)
    src_hmtx: Any = src["hmtx"]
    ref_adv = {
        h: round(src_hmtx.metrics[s][0] * scale)
        for h, s in (*host_to_src_new.items(), *host_to_src_mapped.items())
    }
    extra_moves = sync_variant_advances(face, ref_adv, set(added))
    if "GPOS" in src_ot:
        src_gpos: Any = src_ot["GPOS"].table
        ScalerVisitor(scale).visit(src_gpos)
        gpos_lookups = merge_ot_script(
            face, src_gpos, "GPOS", script_tag, mfs_map, frozenset({"kern"}), mac_map
        )
        shifts = _borrowed_shifts(face, src, scale, host_to_src_mapped, extra_moves)
        shift_anchors(gpos_lookups, shifts)
        if rise:
            shift_anchors(
                gpos_lookups, dict.fromkeys((*added, *host_to_src_mapped), rise), "YCoordinate"
            )
    mapped_codes = {
        code for code, glyph in (face.getBestCmap() or {}).items() if glyph in host_to_src_mapped
    }
    records = [(host_g, name, host_to_src_new[host_g], factor, rise) for host_g in added]
    return records, extra_moves, mapped_codes


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="layout_sync.py")
    parser.add_argument("out")
    parser.add_argument("face")
    parser.add_argument("--base")
    parser.add_argument("--office")
    parser.add_argument("--keep-script", action="append", default=[])
    parser.add_argument(
        "--borrowed-script",
        nargs=4,
        action="append",
        default=[],
        metavar=("SCRIPT", "NAME", "FONT", "FACTOR"),
    )
    parser.add_argument(
        "--script-rise",
        nargs=2,
        action="append",
        default=[],
        metavar=("SCRIPT", "UNITS"),
    )
    args = parser.parse_args(argv)
    face = TTFont(args.face)
    variants, restored = (0, 0)
    if args.keep_script:
        if not args.base:
            raise SystemExit("--keep-script requires --base")
        variants, restored = restore_base_scripts(face, TTFont(args.base), args.keep_script)
    office_tt = TTFont(args.office) if args.office else None
    rises = {script: int(units) for script, units in args.script_rise}
    records: list[tuple[str, str, str, float, int]] = []
    extra_moves: dict[str, int] = {}
    code_groups: list[set[int]] = []
    for script, name, src_path, factor_text in args.borrowed_script:
        recs, moves, codes = merge_borrowed_script(
            face, script, name, src_path, float(factor_text), office_tt, rises.get(script, 0)
        )
        records.extend(recs)
        extra_moves.update(moves)
        code_groups.append(codes)
    sort_ot_tables(face)
    shaped = (
        sync_shaped_advances(face, args.office, code_groups, {r[0] for r in records}, extra_moves)
        if args.office and records
        else 0
    )
    lines = [
        (
            f"{host_g}\t0000\t{name}\t{src_g}\t{factor}\t{extra_moves.get(host_g, 0)}\t{rise}"
            if rise
            else f"{host_g}\t0000\t{name}\t{src_g}\t{factor}\t{extra_moves.get(host_g, 0)}"
        )
        for host_g, name, src_g, factor, rise in records
    ]
    os.makedirs(args.out, exist_ok=True)
    target = os.path.join(args.out, os.path.basename(args.face))
    face.save(target)
    if lines:
        with open(target + ".layout-borrowed.tsv", "w") as file:
            file.write("".join(line + "\n" for line in lines))
    print(
        f"{os.path.basename(target)}: {variants} variants synced, {restored} base GPOS lookups "
        f"restored, {len(lines)} borrowed shaping glyphs added, {shaped} shaped advances synced",
        flush=True,
    )


if __name__ == "__main__":
    main()
