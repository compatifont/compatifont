"""Gives an open-font draft an Arabic part with the Office face's shaping and Noto's outlines.

An upper-bound experiment only, never a build method: it keeps the Office face's `GSUB`, `GPOS`
and `GDEF` tables, subset, in the draft, which the open-fonts plan does not allow in an open font
until the owner decides. No font build calls it, and its drafts stay in the scratch folder.

The Office face (OFFICE, the target's font folder) is subset to its Arabic code points and the
glyphs that its layout reaches from them under the script `arab`, without its hinting, so that
the part keeps the Office face's substitutions, kerning, mark offsets, advances and glyph classes
as metrics, read when this script runs. Every outline of the part is then drawn new from Noto
Naskh Arabic (NOTO, Regular, or Bold for the bold faces), never from the Office face:

- a glyph that HarfBuzz gives the Office face for a code point alone, first, middle or last, or for
  lam-alef: Noto's glyphs of the same cluster, flattened into one glyph standing on the baseline
  and stretched to the Office advance;
- a mark of the character map, or a ligature of marks: Noto's mark glyphs, fitted into the Office
  glyph's box;
- a ligature of letters: Noto's shaping of the same letters, stretched to the Office advance;
- a glyph that a single or alternate substitution gives: the drawing of its source glyph,
  stretched to its own advance;
- any other glyph stays empty, and is counted.

The part's glyph names are dropped. The draft (FACE, with its own Arabic code points and its
script `arab` taken out) and the part are merged into one face, written to OUT with "Draft3" in
its file name made "Draft4". Prints per face the counts of glyphs by how they were drawn, by count
only, and with `--check` the samples whose glyphs, advances and offsets HarfBuzz gives as for the
Office face.

`uv run -q --with fonttools --with uharfbuzz --with freetype-py python3 -I -B arabic_layout.py OUT NOTO OFFICE FACE...`
"""

import collections
import os
import sys
import tempfile
import unicodedata

from fontTools import subset
from fontTools.merge import Merger
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen, RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arabic_ranges  # noqa: E402
import arabic_forms  # noqa: E402
import own_vdmx  # noqa: E402

TATWEEL = arabic_forms.TATWEEL
FORMS = arabic_forms.FORMS
MARK = 3
KEPT_TABLES = ["glyf", "loca", "hmtx", "hhea", "head", "maxp", "cmap", "post", "OS/2", "name", "GSUB", "GPOS", "GDEF"]


def outline(noto, glyphs):
    """Noto's `glyphs` [(glyph id, x, y)] as one recording in Noto units, without the .notdef glyph
    that shaping gives for a character the face lacks."""
    order, glyph_set = noto.getGlyphOrder(), noto.getGlyphSet()
    recording = RecordingPen()
    for glyph, x, y in glyphs:
        if glyph == 0:
            continue
        pen = DecomposingRecordingPen(glyph_set)
        glyph_set[order[glyph]].draw(pen)
        pen.replay(TransformPen(recording, (1, 0, 0, 1, x, y)))
    return recording


def bounds(recording):
    pen = BoundsPen(None)
    recording.replay(pen)
    return pen.bounds


def placed(recording, transform):
    pen = TTGlyphPen(None)
    recording.replay(TransformPen(pen, transform))
    return pen.glyph()


def stretched(recording, scale, advance, noto_advance, lift):
    """`recording` scaled to the draft's units, stretched from `noto_advance` to `advance`."""
    stretch = advance / (noto_advance * scale) if noto_advance else 1
    return placed(recording, (scale * stretch, 0, 0, scale, 0, -lift * scale))


def joined(recording, scale, move, lift, strokes):
    """`recording` in the draft's units (one scale for both sides), moved `move` across and down by
    its lift, never stretched, with each joining stroke (x min, x max, y min, y max) as a
    rectangle."""
    pen = TTGlyphPen(None)
    recording.replay(TransformPen(pen, (scale, 0, 0, scale, move, -lift * scale)))
    for x0, x1, y0, y1 in strokes:
        pen.moveTo((x0, y0))
        pen.lineTo((x0, y1))
        pen.lineTo((x1, y1))
        pen.lineTo((x1, y0))
        pen.closePath()
    return pen.glyph()


def centred(recording, box, scale):
    """`recording` in the draft's units (one scale for both sides), moved across only so that it
    stands in the middle of `box` (x min, y min, x max, y max), and the move; None without a box."""
    have = bounds(recording)
    if not have or not box:
        return None, 0
    move = round((box[0] + box[2]) / 2 - (have[0] + have[2]) / 2 * scale)
    return placed(recording, (scale, 0, 0, scale, move, 0)), move


def fitted(recording, box):
    """`recording` scaled and moved into `box` (x min, y min, x max, y max)."""
    have = bounds(recording)
    if not have or not box:
        return None
    width, height = have[2] - have[0], have[3] - have[1]
    sx = (box[2] - box[0]) / width if width else 1
    sy = (box[3] - box[1]) / height if height else 1
    return placed(recording, (sx, 0, 0, sy, box[0] - have[0] * sx, box[1] - have[1] * sy))


def office_box(office, name):
    glyph = office["glyf"][name]
    if glyph.numberOfContours == 0:
        return None
    glyph.recalcBounds(office["glyf"])
    return (glyph.xMin, glyph.yMin, glyph.xMax, glyph.yMax)


def substitutions(gsub):
    """The sources of each glyph by single and alternate substitutions, and each ligature's
    components, of a `GSUB` table."""
    sources, ligatures = collections.defaultdict(list), {}
    for lookup in gsub.LookupList.Lookup:
        for table in lookup.SubTable:
            table = getattr(table, "ExtSubTable", table)
            for source, target in getattr(table, "mapping", {}).items():
                if isinstance(target, str):
                    sources[target].append(source)
            for source, targets in getattr(table, "alternates", {}).items():
                for target in targets:
                    sources[target].append(source)
            for first, rules in getattr(table, "ligatures", {}).items():
                for rule in rules:
                    ligatures.setdefault(rule.LigGlyph, [first, *rule.Component])
    return sources, ligatures


def part_of(office_path, noto_path, draft_upem):
    """The Arabic part: the Office face subset to its Arabic layout, with Noto's outlines."""
    office = TTFont(office_path)
    full_order = office.getGlyphOrder()
    codes = sorted(code for code in office.getBestCmap() if arabic_ranges.arabic(code))
    options = subset.Options()
    options.layout_features = ["*"]
    options.layout_scripts = ["arab"]
    options.hinting = False
    options.glyph_names = True
    options.legacy_kern = False
    options.drop_tables += ["meta", "DSIG", "kern", "hdmx", "VDMX", "LTSH", "gasp", "fpgm", "prep", "cvt "]
    part = TTFont(office_path)
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=codes)
    subsetter.subset(part)
    for tag in [tag for tag in part.keys() if tag not in KEPT_TABLES and tag != "GlyphOrder"]:
        del part[tag]

    noto = TTFont(noto_path)
    office_shaper, noto_shaper = arabic_forms.Shaper(office_path), arabic_forms.Shaper(noto_path)
    scale = draft_upem / noto["head"].unitsPerEm
    if part["head"].unitsPerEm != draft_upem:
        raise SystemExit(f"{office_path}: units per em {part['head'].unitsPerEm}, the draft's {draft_upem}")
    forms, lam_alefs = arabic_forms.forms_of(office_shaper, noto_shaper, codes)
    noto_classes = noto["GDEF"].table.GlyphClassDef.classDefs
    noto_order = noto.getGlyphOrder()
    noto_cmap = noto.getBestCmap()
    advances = part["hmtx"].metrics
    names = set(part.getGlyphOrder())
    drawings, how = {}, {}

    def draw(name, glyph, kind):
        if name in names and name not in drawings and glyph is not None:
            drawings[name] = glyph
            how[name] = kind

    code_form = {}
    for code, of_code in forms.items():
        for form, (office_id, advance, glyphs, noto_advance) in of_code.items():
            name = full_order[office_id]
            if name not in names:
                continue
            code_form.setdefault(name, (code, form))
            lift = arabic_forms.lift_of(noto, glyphs)
            draw(name, stretched(outline(noto, glyphs), scale, advances[name][0], noto_advance, lift), "shaped")
    for (_, _), (office_id, advance, glyphs, noto_advance) in lam_alefs.items():
        name = full_order[office_id]
        if name not in names:
            continue
        lift = arabic_forms.lift_of(noto, glyphs)
        draw(name, stretched(outline(noto, glyphs), scale, advances[name][0], noto_advance, lift), "shaped")
    office_cmap = office.getBestCmap()
    for code in codes:
        name = office_cmap[code]
        if name in names and unicodedata.category(chr(code)) == "Mn" and code in noto_cmap:
            code_form.setdefault(name, (code, "mark"))
            recording = outline(noto, [(noto.getGlyphID(noto_cmap[code]), 0, 0)])
            draw(name, fitted(recording, office_box(office, name)), "mark")

    sources, ligatures = substitutions(part["GSUB"].table)
    for name, components in ligatures.items():
        if name not in names or not all(component in code_form for component in components):
            continue
        text = [code_form[component][0] for component in components]
        if all(code_form[component][1] == "mark" for component in components):
            shaped = noto_shaper.cluster([TATWEEL, *text], 0, len(text))
            glyphs = [g for g in shaped[0] if noto_classes.get(noto_order[g[0]]) == MARK] if shaped else []
            if glyphs:
                draw(name, fitted(outline(noto, glyphs), office_box(office, name)), "mark ligature")
            continue
        before = [TATWEEL] if code_form[components[0]][1] in ("medi", "fina") else []
        after = [TATWEEL] if code_form[components[-1]][1] in ("init", "medi") else []
        shaped = noto_shaper.cluster(before + text + after, len(before), len(before) + len(text) - 1)
        if shaped:
            glyphs, noto_advance = shaped
            lift = arabic_forms.lift_of(noto, glyphs)
            draw(name, stretched(outline(noto, glyphs), scale, advances[name][0], noto_advance, lift), "ligature")

    changed = True
    while changed:
        changed = False
        for name in names:
            if name in drawings:
                continue
            source = next((s for s in sources.get(name, []) if s in drawings), None)
            if source is None:
                continue
            recording = RecordingPen()
            drawings[source].draw(TransformPen(recording, (1, 0, 0, 1, 0, 0)), part["glyf"])
            source_advance = advances[source][0]
            stretch = advances[name][0] / source_advance if source_advance else 1
            draw(name, placed(recording, (stretch, 0, 0, 1, 0, 0)), "alternate")
            changed = True

    glyf = part["glyf"]
    counts = collections.Counter()
    for name in part.getGlyphOrder():
        glyph = drawings.get(name)
        if glyph is None:
            glyph = TTGlyphPen(None).glyph()
        glyph.recalcBounds(glyf)
        glyf[name] = glyph
        advances[name] = (advances[name][0], getattr(glyph, "xMin", 0))
        counts[how.get(name, "empty")] += 1
    part["post"].formatType = 3.0
    return part, counts


def without_arabic(path):
    """The draft without its Arabic code points and its script `arab`."""
    draft = TTFont(path)
    codes = [code for code in draft.getBestCmap() if not arabic_ranges.arabic(code)]
    options = subset.Options()
    options.layout_features = ["*"]
    options.layout_scripts = [
        record.ScriptTag
        for tag in ("GSUB", "GPOS")
        if tag in draft
        for record in draft[tag].table.ScriptList.ScriptRecord
        if record.ScriptTag != "arab"
    ]
    options.glyph_names = True
    options.hinting = True
    options.legacy_kern = True
    options.name_IDs = ["*"]
    options.name_languages = ["*"]
    options.name_legacy = True
    options.notdef_outline = True
    options.passthrough_tables = True
    options.recalc_bounds = False
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=codes)
    subsetter.subset(draft)
    return draft


def merged(path, part):
    draft = without_arabic(path)
    with tempfile.TemporaryDirectory() as folder:
        first, second = os.path.join(folder, "draft.ttf"), os.path.join(folder, "part.ttf")
        draft.save(first)
        part.save(second)
        font = Merger().merge([first, second])
    if "kern" in draft:
        font["kern"] = draft["kern"]
    font["OS/2"] = draft["OS/2"]
    font["head"].flags = draft["head"].flags
    return font


def check(office_path, draft_path, codes):
    """Samples (each code point in each form, each with each mark, lam with each alef) whose glyph
    advances and offsets HarfBuzz gives as for the Office face, and the Office glyphs that the
    draft does not draw one to one: (equal, samples, unshared, Office glyphs)."""
    import uharfbuzz as hb

    def shaper(path):
        font = hb.Font(hb.Face(open(path, "rb").read()))

        def run(text):
            buffer = hb.Buffer()
            buffer.add_codepoints(text)
            buffer.guess_segment_properties()
            hb.shape(font, buffer, {})
            return [(i.codepoint, p.x_advance, p.x_offset, p.y_offset) for i, p in zip(buffer.glyph_infos, buffer.glyph_positions)]

        return run

    office, draft = shaper(office_path), shaper(draft_path)
    letters = [code for code in codes if unicodedata.category(chr(code)) != "Mn"]
    marks = [code for code in codes if unicodedata.category(chr(code)) == "Mn"]
    texts = [before + [code] + after for code in letters for before, after in FORMS.values()]
    texts += [before + [code, mark] + after for code in letters if code < 0xFB50 for mark in marks for before, after in (FORMS["isol"], FORMS["medi"])]
    texts += [[code, first, second] for code in (0x0628, 0x0627, 0x0644) for first in marks for second in marks]
    texts += [before + [0x0644, alef] for alef in arabic_forms.ALEFS for before in ([], [TATWEEL])]
    equal, pairs = 0, set()
    for text in texts:
        theirs, ours = office(text), draft(text)
        if len(theirs) == len(ours):
            pairs.update((a[0], b[0]) for a, b in zip(theirs, ours))
            equal += all(a[1:] == b[1:] for a, b in zip(theirs, ours))
    by_office, by_draft = collections.defaultdict(set), collections.defaultdict(set)
    for a, b in pairs:
        by_office[a].add(b)
        by_draft[b].add(a)
    unshared = {a for a, bs in by_office.items() if len(bs) > 1 or any(len(by_draft[b]) > 1 for b in bs)}
    return equal, len(texts), len(unshared), len(by_office)


def main():
    arguments = sys.argv[1:]
    checking = "--check" in arguments
    arguments = [argument for argument in arguments if argument != "--check"]
    out, noto_dir, office_dir, faces = arguments[0], arguments[1], arguments[2], arguments[3:]
    os.makedirs(out, exist_ok=True)
    office = own_vdmx.office_faces(office_dir)
    for path in faces:
        face = TTFont(path, lazy=True)
        family, style = own_vdmx.names(face)
        office_face = office[(family, style)]
        target = os.path.join(out, os.path.basename(path).replace("Draft3", "Draft4"))
        office_codes = [code for code in TTFont(office_face.path, lazy=True).getBestCmap() if arabic_ranges.arabic(code)]
        if not office_codes:
            TTFont(path).save(target)
            print(f"{os.path.basename(path)}: no Arabic", flush=True)
            continue
        noto = os.path.join(noto_dir, f"NotoNaskhArabic-{'Bold' if 'bold' in style else 'Regular'}.ttf")
        part, counts = part_of(office_face.path, noto, face["head"].unitsPerEm)
        merged(path, part).save(target)
        line = f"{os.path.basename(path)}: {dict(counts)}"
        if checking:
            equal, samples, unshared, glyphs = check(office_face.path, target, sorted(office_codes))
            line += f"; samples as the Office face {equal} of {samples}; unshared {unshared} of {glyphs}"
        print(line, flush=True)


if __name__ == "__main__":
    main()
