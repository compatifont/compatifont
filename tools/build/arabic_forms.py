"""Gives an open-font draft an Arabic part that shapes as the Office font shapes it, from Noto's
outlines: one glyph for each glyph that the Office face draws Arabic with, standing on the baseline.

HarfBuzz shapes each Arabic code point that the Office face maps alone, first (before a tatweel),
in the middle (between two) and last (after one), and lam with each alef alone and last, in the
Office face and in Noto Naskh Arabic (NOTO, Regular, or Bold for the bold faces). Where the Office
face gives the character's cluster one glyph, the draft gets one glyph for each distinct glyph of
the Office face, shared as the Office face shares it by letters, forms and presentation forms, so
that F-Office's PDF, which records one text per glyph, records the same text: Noto's glyphs of the
first cluster that the Office face draws with it (a letter, its dots and its other parts) drawn
into one simple glyph at their shaped places, its letter on the baseline, stretched to the Office
face's advance of the cluster. Marks (category Mn) keep Noto's own outline with no advance. The
draft's character map takes each code point to the draft's glyph of the glyph that the Office
face's character map gives it (a letter's nominal glyph, drawn as the form that the Office face
draws with it, or as its isolated form when it draws none), and drops
the Arabic code points that the Office face does not map; its `GSUB` script `arab` takes only new
lookups: `isol`, `init`, `medi` and `fina` single substitutions from the nominal glyph to the
forms and `rlig` ligatures of lam and alef; its `GPOS` script `arab` only a `mark` feature that puts a mark above or below a letter's
box at its middle (a mark whose Noto outline lies below the baseline goes below). Everything
outside the script `arab` stays the draft's. No outline, anchor or table of the Office face is
used: only its character map, which of its glyphs are the same, and the glyph count and advance
of each shaped cluster.

Writes each FACE (a draft file) to OUT with "Draft3" in its file name made "Draft4", and prints
per face the counts of glyphs made and of the Office glyphs that the draft does not draw one to one
with a glyph of its own ("unshared"), by count only.

`uv run -q --with fonttools --with uharfbuzz --with freetype-py python3 -I -B arabic_forms.py OUT NOTO OFFICE FACE...`
"""
import os
import sys
import unicodedata

import uharfbuzz as hb
from fontTools.otlLib import builder as otl
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arabic_ranges  # noqa: E402
import own_vdmx  # noqa: E402

TATWEEL = 0x0640
LAM = 0x0644
ALEFS = (0x0622, 0x0623, 0x0625, 0x0627)
FORMS = {"isol": ([], []), "init": ([], [TATWEEL]), "medi": ([TATWEEL], [TATWEEL]), "fina": ([TATWEEL], [])}
TAGGED_FORMS = {"<isolated>": "isol", "<initial>": "init", "<medial>": "medi", "<final>": "fina"}


def decomposed(code):
    """The form and the characters of the compatibility decomposition of the presentation form
    `code`, such as ("medi", [0x0633]) for the medial seen, or None."""
    parts = unicodedata.decomposition(chr(code)).split()
    if not parts or parts[0] not in TAGGED_FORMS:
        return None
    return TAGGED_FORMS[parts[0]], [int(part, 16) for part in parts[1:]]
MARK_GAP = 0.04
BASE, LIGATURE, MARK = 1, 2, 3


class Shaper:
    def __init__(self, path):
        self.font = hb.Font(hb.Face(open(path, "rb").read()))

    def cluster(self, codes, first, last):
        """The glyphs of the characters `first` to `last` of `codes` as HarfBuzz shapes them, as
        (glyph id, x, y) from the left edge of the cluster, with the cluster's advance; None when
        none of its glyphs belongs to these characters alone."""
        buffer = hb.Buffer()
        buffer.add_codepoints(codes)
        buffer.guess_segment_properties()
        hb.shape(self.font, buffer, {})
        pen, left, glyphs, advance = 0, None, [], 0
        for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
            if first <= info.cluster <= last:
                left = pen if left is None else left
                glyphs.append((info.codepoint, pen - left + position.x_offset, position.y_offset))
                advance += position.x_advance
            pen += position.x_advance
        return (glyphs, advance) if glyphs else None


def unshared(office_path, draft_path, codes):
    """The Office face's glyphs that the draft does not draw with one glyph of its own, one to one,
    over each code point in each form and lam with each alef: (unshared, Office glyphs seen)."""
    office, draft = Shaper(office_path), Shaper(draft_path)
    texts = [before + [code] + after for code in codes for before, after in FORMS.values()]
    texts += [before + [LAM, alef] for alef in ALEFS for before in ([], [TATWEEL])]
    pairs = set()
    for text in texts:
        theirs, ours = office.cluster(text, 0, len(text)), draft.cluster(text, 0, len(text))
        if theirs and ours and len(theirs[0]) == len(ours[0]):
            pairs.update((a[0], b[0]) for a, b in zip(theirs[0], ours[0]))
    office_ids = {a for a, _ in pairs}
    by_office, by_draft = {}, {}
    for a, b in pairs:
        by_office.setdefault(a, set()).add(b)
        by_draft.setdefault(b, set()).add(a)
    bad = {a for a, bs in by_office.items() if len(bs) > 1 or any(len(by_draft[b]) > 1 for b in bs)}
    return len(bad), len(office_ids)


def drawn(noto, noto_order, glyphs, scale, stretch, lift):
    """One simple glyph of Noto's `glyphs` at their places, scaled and stretched, lifted by
    `lift` Noto units."""
    pen = TTGlyphPen(None)
    glyph_set = noto.getGlyphSet()
    for glyph, x, y in glyphs:
        outline = DecomposingRecordingPen(glyph_set)
        glyph_set[noto_order[glyph]].draw(outline)
        outline.replay(TransformPen(pen, (scale * stretch, 0, 0, scale, x * scale * stretch, (y - lift) * scale)))
    return pen.glyph()


def forms_of(office, noto, codes):
    """{code: {form: (office glyph id, office advance, noto glyphs, noto advance)}} and the lam-alef
    ligatures {(alef, form): (...)}. A presentation form that Noto lacks takes Noto's shaping of
    its decomposition in the decomposition's form."""
    forms = {}
    for code in codes:
        if unicodedata.category(chr(code)) == "Mn":
            continue
        for form, (before, after) in FORMS.items():
            text = before + [code] + after
            at = len(before)
            theirs, ours = office.cluster(text, at, at), noto.cluster(text, at, at)
            found = decomposed(code)
            if found and (ours is None or any(glyph == 0 for glyph, _, _ in ours[0])):
                own_before, own_after = FORMS[found[0]]
                ours = noto.cluster(own_before + found[1] + own_after, len(own_before), len(own_before) + len(found[1]) - 1)
            if theirs and ours and len(theirs[0]) == 1:
                forms.setdefault(code, {})[form] = (theirs[0][0][0], theirs[1], ours[0], ours[1])
    ligatures = {}
    for alef in ALEFS:
        if alef not in codes or LAM not in codes:
            continue
        for form, before in (("isol", []), ("fina", [TATWEEL])):
            text = before + [LAM, alef]
            at = len(before)
            theirs, ours = office.cluster(text, at, at + 1), noto.cluster(text, at, at + 1)
            if theirs and ours and len(theirs[0]) == 1:
                ligatures[(alef, form)] = (theirs[0][0][0], theirs[1], ours[0], ours[1])
    return forms, ligatures


def lift_of(noto, glyphs):
    """The y offset of the cluster's letter: of its first glyph that is not a mark."""
    classes = noto["GDEF"].table.GlyphClassDef.classDefs if "GDEF" in noto else {}
    order = noto.getGlyphOrder()
    for glyph, _, y in glyphs:
        if classes.get(order[glyph]) != MARK:
            return y
    return 0


def add_glyph(font, name, glyph, advance, kind, classes):
    glyph.recalcBounds(font["glyf"])
    font["glyf"].glyphs[name] = glyph
    font.glyphOrder.append(name)
    font["hmtx"].metrics[name] = (max(0, round(advance)), getattr(glyph, "xMin", 0))
    classes[name] = kind


def single(mapping):
    return otl.buildLookup([otl.buildSingleSubstSubtable(mapping)]) if mapping else None


def arab_script(table, features):
    """Points the script `arab` of `table` at the features `features` [(tag, lookup or list of
    lookups)] alone."""
    lookups = table.LookupList.Lookup
    indices = []
    for tag, lookup in features:
        if lookup is None:
            continue
        own = lookup if isinstance(lookup, list) else [lookup]
        lookups.extend(own)
        record = ot.FeatureRecord()
        record.FeatureTag = tag
        record.Feature = ot.Feature()
        record.Feature.FeatureParams = None
        record.Feature.LookupListIndex = list(range(len(lookups) - len(own), len(lookups)))
        record.Feature.LookupCount = len(own)
        table.FeatureList.FeatureRecord.append(record)
        indices.append(len(table.FeatureList.FeatureRecord) - 1)
    table.LookupList.LookupCount = len(lookups)
    table.FeatureList.FeatureCount = len(table.FeatureList.FeatureRecord)
    language = ot.LangSys()
    language.LookupOrder = None
    language.ReqFeatureIndex = 0xFFFF
    language.FeatureIndex = indices
    language.FeatureCount = len(indices)
    script = ot.Script()
    script.DefaultLangSys = language
    script.LangSysRecord = []
    script.LangSysCount = 0
    records = [record for record in table.ScriptList.ScriptRecord if record.ScriptTag != "arab"]
    record = ot.ScriptRecord()
    record.ScriptTag = "arab"
    record.Script = script
    records.append(record)
    records.sort(key=lambda r: r.ScriptTag)
    table.ScriptList.ScriptRecord = records
    table.ScriptList.ScriptCount = len(records)


def rebuilt(path, noto_path, office_path):
    font = TTFont(path)
    office_face = TTFont(office_path, lazy=True)
    codes = sorted(code for code in office_face.getBestCmap() if arabic_ranges.arabic(code))
    if not codes:
        return font, {}
    noto = TTFont(noto_path)
    noto_order = noto.getGlyphOrder()
    office, noto_shaper = Shaper(office_path), Shaper(noto_path)
    scale = font["head"].unitsPerEm / noto["head"].unitsPerEm
    forms, ligatures = forms_of(office, noto_shaper, codes)
    font.glyphOrder = list(font.getGlyphOrder())
    classes = font["GDEF"].table.GlyphClassDef.classDefs

    def make(name, entry, kind):
        _, advance, glyphs, noto_advance = entry
        stretch = advance / (noto_advance * scale) if noto_advance else 1
        add_glyph(font, name, drawn(noto, noto_order, glyphs, scale, stretch, lift_of(noto, glyphs)), advance, kind, classes)

    office_cmap = office_face.getBestCmap()
    by_office = {}

    def shared(office_id, name, entry):
        """The draft's one glyph for the Office face's glyph `office_id`, made at its first use."""
        if office_id not in by_office:
            by_office[office_id] = name
            make(name, entry, BASE)
        return by_office[office_id]

    cmap_names = {}
    substitutions = {"isol": {}, "init": {}, "medi": {}, "fina": {}}
    conflicts = 0
    for code, of_code in forms.items():
        if "isol" not in of_code:
            continue
        names = {form: shared(entry[0], f"ar{code:04X}.{form}", entry) for form, entry in of_code.items()}
        nominal = shared(office_face.getGlyphID(office_cmap[code]), f"ar{code:04X}", of_code["isol"])
        for form, name in names.items():
            if name != nominal and substitutions[form].setdefault(nominal, name) != name:
                conflicts += 1
        cmap_names[code] = nominal
    marks = {}
    noto_cmap = noto.getBestCmap()
    for code in codes:
        if unicodedata.category(chr(code)) == "Mn" and code in noto_cmap:
            name = f"ar{code:04X}.mark"
            add_glyph(font, name, drawn(noto, noto_order, [(noto.getGlyphID(noto_cmap[code]), 0, 0)], scale, 1, 0), 0, MARK, classes)
            marks[name] = font["glyf"][name]
            cmap_names[code] = name
    ligature_rules = {}
    for (alef, form), entry in ligatures.items():
        name = shared(entry[0], f"lamalef{alef:04X}.{form}", entry)
        lam = "init" if form == "isol" else "medi"
        lam_name = substitutions[lam].get(cmap_names.get(LAM))
        alef_name = substitutions["fina"].get(cmap_names.get(alef))
        if lam_name and alef_name:
            ligature_rules[(lam_name, alef_name)] = name
    for code in codes:
        if code not in cmap_names and office_face.getGlyphID(office_cmap[code]) in by_office:
            cmap_names[code] = by_office[office_face.getGlyphID(office_cmap[code])]
    for table in font["cmap"].tables:
        if table.isUnicode():
            for code in [code for code in table.cmap if arabic_ranges.arabic(code)]:
                del table.cmap[code]
            for code, name in cmap_names.items():
                if code <= 0xFFFF or table.format in (12, 13):
                    table.cmap[code] = name
    gsub = [(form, single(substitutions[form])) for form in ("isol", "init", "medi", "fina")]
    if ligature_rules:
        gsub.append(("rlig", otl.buildLookup([otl.buildLigatureSubstSubtable(ligature_rules)])))
    arab_script(font["GSUB"].table, gsub)
    font.setGlyphOrder(font.glyphOrder)
    font["glyf"].setGlyphOrder(font.glyphOrder)
    bases = [name for name, kind in classes.items() if kind == BASE and name.startswith(("ar", "lamalef")) and name in font["glyf"].glyphs]
    if marks and bases:
        above, below = {}, {}
        for name, glyph in marks.items():
            middle = (getattr(glyph, "xMin", 0) + getattr(glyph, "xMax", 0)) / 2
            if getattr(glyph, "yMax", 0) < 0:
                below[name] = (1, otl.buildAnchor(round(middle), getattr(glyph, "yMax", 0)))
            else:
                above[name] = (0, otl.buildAnchor(round(middle), getattr(glyph, "yMin", 0)))
        gap = MARK_GAP * font["head"].unitsPerEm
        base_anchors = {}
        for name in bases:
            glyph = font["glyf"][name]
            middle = round(font["hmtx"].metrics[name][0] / 2)
            base_anchors[name] = {
                0: otl.buildAnchor(middle, round(getattr(glyph, "yMax", 0) + gap)),
                1: otl.buildAnchor(middle, round(getattr(glyph, "yMin", 0) - gap)),
            }
        subtables = otl.buildMarkBasePos(above | below, base_anchors, font.getReverseGlyphMap(rebuild=True))
        arab_script(font["GPOS"].table, [("mark", otl.buildLookup(subtables))])
    else:
        arab_script(font["GPOS"].table, [])
    font["GDEF"].table.GlyphClassDef.classDefs = classes
    counts = {
        "letters": len(cmap_names) - len(marks),
        "glyphs": len(by_office),
        "marks": len(marks),
        "lam-alef": len(ligature_rules),
        "conflicts": conflicts,
    }
    return font, counts


def main():
    out, noto_dir, office_dir, faces = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
    os.makedirs(out, exist_ok=True)
    office = own_vdmx.office_faces(office_dir)
    for path in faces:
        face = TTFont(path, lazy=True)
        family, style = own_vdmx.names(face)
        office_face = office[(family, style)]
        noto = os.path.join(noto_dir, f"NotoNaskhArabic-{'Bold' if 'bold' in style else 'Regular'}.ttf")
        font, counts = rebuilt(path, noto, office_face.path)
        saved = os.path.join(out, os.path.basename(path).replace("Draft3", "Draft4"))
        font.save(saved)
        if counts:
            codes = sorted(code for code in font.getBestCmap() if arabic_ranges.arabic(code))
            counts["unshared"], counts["office glyphs"] = unshared(office_face.path, saved, codes)
        print(f"{os.path.basename(path)}: {counts}", flush=True)


if __name__ == "__main__":
    main()
