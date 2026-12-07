"""office_values.py OUT OFFICE FACE...: gives each face of a draft the values of the Office face of
its family and style in OFFICE (name IDs 1 and 2) that a layout reads at small sizes and in
positioning, as the drafts take the Office advances and kerning: the Office face's `gasp` and
`VDMX` tables, each glyph's `LTSH` threshold of the Office glyph of the same character, the
glyph class of the Office glyph of the same character outside Arabic where either face makes it a
mark or a ligature (a mark loses its advance and lookups skip it), the
kerning that the Office face's `GPOS` gives pairs of characters that its `kern` table lacks, and
the places of marks outside the Arabic script observed with HarfBuzz.

Kerning: every pair of characters that the pair positioning lookups of either face's feature
`kern` cover is shaped with both faces; where the first glyph's advance changes otherwise, a
pair lookup run after the face's own adds the difference. The Office face kerns a pair also with
a mark between its letters, so the kerning lookups outside Arabic skip marks; each pair that the
Office face kerns is shaped with each of `ACROSS` between its letters to count it. Marks: each letter of each script but
Arabic with each mark, both shaped with both faces; where the mark lands elsewhere, a mark
attachment lookup run after the face's own, which sets the mark's place, attaches it at an anchor
on that letter corrected twice by the remaining difference. Stacks: the texts of a letter with two
marks that compatifont shapes (each script but Arabic with at most 400 letters, each letter with
each ordered pair of the script's marks); where the second mark lands elsewhere, it attaches to
the first mark (mark to mark, run after the rest, in each script) when the Office face
puts it at one place from the first mark on every letter of the script, and to the letter otherwise, as does a first mark that lands
elsewhere; a mark attaches to the letter only where the Office face puts it at the same place
when it stands alone on that letter, or where the two alone become one glyph. The Office face also puts a second mark at its place from
the first after a letter that took a mark into itself, after a joiner and with no letter at all:
each ordered pair of marks alone, and with the combining grapheme joiner between them, which keeps
them in that order, shaped in each script that the face's `GPOS` lists, gives the
Office face's place of the second mark from the first. These places take the place of the face's
own mark-to-mark lookups outside Arabic, and a mark skips the marks that it does not stack on
before it finds one it stacks on, as the Office face's marks do. The values are read from OFFICE when
it runs and written into the drafts in the scratch folder only, never committed. Prints per face
the counts of pairs and marks that differ before and after, never a value of the Office face.

`uv run -q --with fonttools --with uharfbuzz --with freetype-py python3 -I -B office_values.py OUT OFFICE FACE...`
"""
import collections
import copy
import io
import os
import sys
import unicodedata

import uharfbuzz as hb
from fontTools.otlLib import builder as otl
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import otTables

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kern_pairs  # noqa: E402
import own_vdmx  # noqa: E402
import shaping_samples  # noqa: E402

CORRECTIONS = 2
LIGATURE, MARK = 2, 3
IGNORE_MARKS = 0x8
ACROSS = (0x0301, 0x0323, 0x0347)
STACK_ROUNDS = 4
STACK_PASSES = 3
JOINER = 0x034F
COPIED = ("gasp", "VDMX")


def gdef_class(font, name):
    return font["GDEF"].table.GlyphClassDef.classDefs.get(name) if "GDEF" in font else None


def compiled(font):
    data = io.BytesIO()
    font.save(data)
    return data.getvalue()


def shaper(data, script=None):
    """Shapes texts with the face of `data`, in `script` (ISO 15924) or the script of the text."""
    font = hb.Font(hb.Face(data))

    def shape(text):
        buffer = hb.Buffer()
        buffer.add_codepoints(text)
        if script is not None:
            buffer.script = script
        buffer.guess_segment_properties()
        hb.shape(font, buffer, {})
        glyphs, pen = [], 0
        for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
            glyphs.append((info.codepoint, info.cluster, position.x_advance - font.get_glyph_h_advance(info.codepoint),
                           position.x_offset, position.y_offset, pen + position.x_offset))
            pen += position.x_advance
        return glyphs

    return shape, font


def cached(shape):
    """`shape` remembering its results, for the Office face that every round shapes again."""
    results = {}

    def remembered(text):
        key = tuple(text)
        if key not in results:
            results[key] = shape(text)
        return results[key]

    return remembered


def copy_tables(font, office):
    for tag in COPIED:
        if tag in office:
            table = newTable(tag)
            table.decompile(office.getTableData(tag), font)
            font[tag] = table
        elif tag in font:
            del font[tag]


def set_ltsh(font, office):
    """Each glyph of a character that both map takes the threshold of the Office glyph of that
    character; returns how many."""
    if "LTSH" not in office or "LTSH" not in font:
        return 0
    theirs, office_cmap = office["LTSH"].yPels, office.getBestCmap()
    taken = 0
    for code, name in font.getBestCmap().items():
        if code in office_cmap and office_cmap[code] in theirs:
            font["LTSH"].yPels[name] = theirs[office_cmap[code]]
            taken += 1
    return taken


def set_classes(font, office):
    """Each glyph of a character outside Arabic that both map takes the `GDEF` glyph class of
    the Office glyph of that character where either is a ligature or a mark; returns how many
    change."""
    from fontTools import unicodedata as ucd
    if "GDEF" not in office or "GDEF" not in font:
        return 0
    theirs, ours = office["GDEF"].table.GlyphClassDef.classDefs, font["GDEF"].table.GlyphClassDef.classDefs
    office_cmap, changed = office.getBestCmap(), 0
    for code, name in font.getBestCmap().items():
        if code not in office_cmap or ucd.script(chr(code)) == "Arab":
            continue
        wanted, have = theirs.get(office_cmap[code], 0), ours.get(name, 0)
        if wanted != have and {wanted, have} & {LIGATURE, MARK}:
            ours[name] = wanted
            changed += 1
    return changed


def mark_texts(font, office):
    """[(letter, mark)] of each script but Arabic: every letter that both map with every mark."""
    shared = set(font.getBestCmap()) & set(office.getBestCmap())
    marks = [code for code in sorted(shared) if unicodedata.category(chr(code)) == "Mn" and shaping_samples.script(code) == "Zinh"]
    letters = [
        code for code in sorted(shared)
        if unicodedata.category(chr(code)).startswith("L") and shaping_samples.script(code) not in ("Arab", "Zyyy", "Zinh")
        and not (0xFB00 <= code <= 0xFDFF or 0xFE70 <= code <= 0xFEFF)
    ]
    return [(letter, mark) for letter in letters for mark in marks]


def stack_texts(font, office_path, path):
    """The texts of a letter with an ordered pair of marks that compatifont shapes, of each script
    but Arabic with at most `MOST_LETTERS_FOR_PAIRS` letters that both faces map."""
    from fontTools import unicodedata as ucd
    shared = set(font.getBestCmap()) & set(TTFont(office_path, lazy=True).getBestCmap())
    letters = collections.Counter(
        ucd.script(chr(code)) for code in shared
        if unicodedata.category(chr(code)) not in ("Mn", "Me") and not (0xFB00 <= code <= 0xFDFF or 0xFE70 <= code <= 0xFEFF)
    )
    texts = []
    for script, count in sorted(letters.items()):
        if script in ("Arab", "Zinh", "Zyyy", "Zzzz") or count > shaping_samples.MOST_LETTERS_FOR_PAIRS:
            continue
        texts += [text for kind, text in shaping_samples.mark_samples(script, office_path, path, shared) if kind == "letter, two marks"]
    return texts


def kern_texts(path, office_path):
    (first_a, second_a), (first_b, second_b) = kern_pairs.covered(office_path), kern_pairs.covered(path)
    shared = set(TTFont(office_path, lazy=True).getBestCmap()) & set(TTFont(path, lazy=True).getBestCmap())
    return [(a, b) for a in sorted((first_a | first_b) & shared) for b in sorted((second_a | second_b) & shared)]


def across_texts(pair_texts, theirs):
    """Each pair of `pair_texts` that the Office face kerns with each mark of `ACROSS` between
    its letters."""
    texts = []
    for first, second in pair_texts:
        shaped = theirs([first, second])
        if len(shaped) == 2 and shaped[0][2] != 0:
            texts += [(first, mark, second) for mark in ACROSS]
    return texts


def differing_across(texts, theirs, ours):
    """How many texts of a letter, a mark and a letter give the first letter another advance."""
    return sum(1 for text in texts if (a := theirs(list(text)))[0][2] != (b := ours(list(text)))[0][2] or len(a) != len(b))


def skip_marks_in_kerning(table):
    """Sets the flag that skips marks on each lookup of the `kern` features outside Arabic and on
    the lookups that they call; returns how many."""
    arabic = {index for script, lang in languages(table) if script == "arab" for index in lang.FeatureIndex}
    waiting = [
        lookup for script, lang in languages(table) if script != "arab" for index in lang.FeatureIndex
        if index not in arabic and table.FeatureList.FeatureRecord[index].FeatureTag == "kern"
        for lookup in table.FeatureList.FeatureRecord[index].Feature.LookupListIndex
    ]
    done = set()
    while waiting:
        index = waiting.pop()
        if index in done:
            continue
        done.add(index)
        lookup = table.LookupList.Lookup[index]
        lookup.LookupFlag |= IGNORE_MARKS
        for subtable in lookup.SubTable:
            subtable = getattr(subtable, "ExtSubTable", subtable)
            waiting += [record.LookupListIndex for record in called(subtable)]
    return len(done)


def called(subtable):
    """The lookup records of a contextual subtable."""
    records = list(getattr(subtable, "PosLookupRecord", None) or [])
    for name in ("PosRuleSet", "PosClassSet", "ChainPosRuleSet", "ChainPosClassSet"):
        for rule_set in getattr(subtable, name, None) or []:
            for rule in (rule_set and (getattr(rule_set, "PosRule", None) or getattr(rule_set, "PosClassRule", None)
                                       or getattr(rule_set, "ChainPosRule", None) or getattr(rule_set, "ChainPosClassRule", None))) or []:
                records += rule.PosLookupRecord
    return records


def differing_kerning(texts, theirs, ours):
    """{(first glyph, second glyph): the change of the first advance still missing} of the texts
    that shape to two glyphs in both faces."""
    found = {}
    for text in texts:
        a, b = theirs(list(text)), ours(list(text))
        if len(a) == len(b) == 2 and a[0][2] != b[0][2]:
            found.setdefault((b[0][0], b[1][0]), a[0][2] - b[0][2])
    return found


def differing_marks(texts, theirs, ours, mark_glyphs):
    """{(base glyph, mark glyph): (dx, dy) still missing} of the texts that shape to the same
    clusters in both faces, with one mark glyph and one other glyph."""
    found = {}
    for text in texts:
        a, b = theirs(list(text)), ours(list(text))
        if len(a) != 2 or len(b) != 2 or [g[1] for g in a] != [g[1] for g in b]:
            continue
        at = [i for i, glyph in enumerate(b) if glyph[0] in mark_glyphs]
        if len(at) != 1:
            continue
        mark, base = b[at[0]], b[1 - at[0]]
        moved = (a[at[0]][3] - mark[3], a[at[0]][4] - mark[4])
        if moved != (0, 0):
            found.setdefault((base[0], mark[0]), moved)
    return found


def ensure_gpos(font):
    """Creates a minimal empty `GPOS` table with a `DFLT` script record when `font` lacks one."""
    if "GPOS" in font:
        return
    lang = otTables.LangSys()
    lang.LookupOrder, lang.ReqFeatureIndex, lang.FeatureIndex, lang.FeatureCount = None, 0xFFFF, [], 0
    script = otTables.Script()
    script.DefaultLangSys, script.LangSysRecord, script.LangSysCount = lang, [], 0
    record = otTables.ScriptRecord()
    record.ScriptTag, record.Script = "DFLT", script
    gpos = otTables.GPOS()
    gpos.Version = 0x00010000
    gpos.ScriptList = otTables.ScriptList()
    gpos.ScriptList.ScriptRecord, gpos.ScriptList.ScriptCount = [record], 1
    gpos.FeatureList = otTables.FeatureList()
    gpos.FeatureList.FeatureRecord, gpos.FeatureList.FeatureCount = [], 0
    gpos.LookupList = otTables.LookupList()
    gpos.LookupList.Lookup, gpos.LookupList.LookupCount = [], 0
    table = newTable("GPOS")
    table.table = gpos
    font["GPOS"] = table


def add_scripts(font, office):
    """Gives the face's `GPOS` a script record of its own, a copy of `DFLT`'s, for each script
    that the Office face's `GPOS` lists and the face's does not; returns how many."""
    ensure_gpos(font)
    table = font["GPOS"].table
    have = {record.ScriptTag for record in table.ScriptList.ScriptRecord}
    default = next((record for record in table.ScriptList.ScriptRecord if record.ScriptTag == "DFLT"), None)
    if default is None or default.Script.DefaultLangSys is None:
        return 0
    added = 0
    for record in office["GPOS"].table.ScriptList.ScriptRecord:
        if record.ScriptTag in have:
            continue
        script = otTables.Script()
        script.DefaultLangSys = copy.deepcopy(default.Script.DefaultLangSys)
        script.LangSysRecord, script.LangSysCount = [], 0
        new = otTables.ScriptRecord()
        new.ScriptTag, new.Script = record.ScriptTag, script
        table.ScriptList.ScriptRecord.append(new)
        added += 1
    table.ScriptList.ScriptRecord.sort(key=lambda record: record.ScriptTag)
    table.ScriptList.ScriptCount = len(table.ScriptList.ScriptRecord)
    return added


def pair_scripts(font):
    """{script tag of the face's `GPOS` but `arab`: the ISO 15924 script to shape it in, or
    None for `DFLT`, shaped in the script of the text}."""
    from fontTools import unicodedata as ucd
    found = {}
    for record in font["GPOS"].table.ScriptList.ScriptRecord:
        tag = record.ScriptTag
        if tag == "DFLT":
            found[tag] = None
        elif tag != "arab":
            script = ucd.ot_tag_to_script(tag)
            if script is not None:
                found[tag] = script
    return found


def office_stacks(marks, theirs, ours, mark_glyphs, scripts):
    """The ordered pairs of `marks` alone, shaped by `theirs` and `ours` {script tag: shape} in
    `scripts` {script tag: ISO 15924 script or None}: ({script tag: {(first mark, second mark):
    the second mark's place from the first}} of the pairs that the Office face stacks, and how
    many pairs the draft places otherwise)."""
    from fontTools import unicodedata as ucd
    found, differing = collections.defaultdict(dict), 0
    for tag, script in scripts.items():
        right_to_left = script and ucd.script_horizontal_direction(script, "LTR") == "RTL"
        for first in marks:
            for second in marks:
                # The joiner keeps the marks in this order, which the shaper would otherwise sort.
                for text in ([first, second], [first, JOINER, second]):
                    a, b = theirs[tag](text), ours[tag](text)
                    one, two = (len(text) - 1, 0) if right_to_left else (0, len(text) - 1)
                    if len(a) != len(text) or len(b) != len(text) or [g[1] for g in a] != [g[1] for g in b] \
                            or b[one][0] not in mark_glyphs or b[two][0] not in mark_glyphs:
                        continue
                    at = place(a[two], a[one])
                    differing += at != place(b[two], b[one])
                    if at != (0, 0):
                        found[tag][(b[one][0], b[two][0])] = at
    return found, differing


def place(glyph, origin):
    """Where `glyph` stands from `origin` along and across the line."""
    return (glyph[5] - origin[5], glyph[4] - origin[4])


def script_tags(font):
    """The `GPOS` script tag that HarfBuzz takes for a character in the face."""
    from fontTools import unicodedata as ucd
    have = {record.ScriptTag for record in font["GPOS"].table.ScriptList.ScriptRecord}
    fallback = "DFLT" if "DFLT" in have else "latn"
    return lambda code: next((tag for tag in ucd.ot_tags_from_script(ucd.script(chr(code))) if tag in have), fallback)


def differing_stacks(texts, theirs, ours, mark_glyphs, script_tag, nominal):
    """The texts that shape to a letter and two marks with the same clusters in both faces, where
    a mark lands elsewhere: ({script tag: {(first mark, second mark): the second mark's place
    from the first}} of the pairs that the Office face puts at one place from the first mark on
    every letter of the script,
    {(letter, mark): the mark's place from the letter} of the first marks and of the second marks
    of the other pairs, where the Office face puts the mark there when it stands alone on the
    letter, or where GSUB substituted the base into an alternate glyph, the place of most texts),
    and how many texts differ."""

    def alone(letter, mark, right_to_left):
        """The mark's place on the letter alone, None where the two become one glyph."""
        single = theirs([letter, mark])
        if len(single) != 2:
            return None
        base, glyph = (1, 0) if right_to_left else (0, 1)
        return place(single[glyph], single[base])

    from_first, wrong, differing = collections.defaultdict(collections.Counter), [], 0
    for text in texts:
        a, b = theirs(text), ours(text)
        if len(a) != 3 or len(b) != 3 or [g[1] for g in a] != [g[1] for g in b]:
            continue
        base, first, second = (0, 1, 2) if b[0][0] not in mark_glyphs else (2, 1, 0)
        if b[base][0] in mark_glyphs or b[first][0] not in mark_glyphs or b[second][0] not in mark_glyphs:
            continue
        key = (script_tag(text[0]), b[first][0], b[second][0])
        from_first[key][place(a[second], a[first])] += 1
        first_wrong = place(a[first], a[base]) != place(b[first], b[base])
        if first_wrong or place(a[second], a[base]) != place(b[second], b[base]):
            differing += 1
            wrong.append((text, key, a, b, base, first, second, first_wrong))
    stacked, by_letter = collections.defaultdict(dict), collections.defaultdict(collections.Counter)
    for text, key, a, b, base, first, second, first_wrong in wrong:
        marks = [(first, text[1])] if first_wrong else []
        if len(from_first[key]) == 1:
            stacked[key[0]][key[1:]] = next(iter(from_first[key]))
        else:
            marks.append((second, text[2]))
        alt_base = b[base][0] != nominal.get(text[0])
        for glyph, code in marks:
            at = place(a[glyph], a[base])
            if alt_base or alone(text[0], code, base == 2) in (None, at):
                by_letter[(b[base][0], b[glyph][0])][at] += 1
    return stacked, {key: places.most_common(1)[0][0] for key, places in by_letter.items()}, differing


def is_mark_to_mark(lookup):
    if lookup.LookupType == 9:
        return all(subtable.ExtensionLookupType == 6 for subtable in lookup.SubTable)
    return lookup.LookupType == 6


def mark_to_mark(mark, firsts, glyph_map):
    """A mark-to-mark subtable that attaches `mark` at its origin to each glyph of `firsts`
    {glyph: {0: anchor}}."""
    table = otTables.MarkMarkPos()
    table.Format = 1
    table.Mark1Coverage = otl.buildCoverage([mark], glyph_map)
    table.Mark1Array = otl.buildMarkArray({mark: (0, otl.buildAnchor(0, 0))}, glyph_map)
    names = sorted(firsts, key=glyph_map.get)
    table.Mark2Coverage = otl.buildCoverage(names, glyph_map)
    table.Mark2Array = otTables.Mark2Array()
    table.Mark2Array.Mark2Record = [otl.buildMark2Record([firsts[name][0]]) for name in names]
    table.Mark2Array.Mark2Count = len(names)
    table.ClassCount = 1
    return table


class Added:
    """The lookups and features that this tool adds to the face's `GPOS`, made again each time."""

    def __init__(self, font):
        table = font["GPOS"].table
        self.font = font
        self.start = (len(table.LookupList.Lookup), len(table.FeatureList.FeatureRecord))
        self.lookups = [list(record.Feature.LookupListIndex) for record in table.FeatureList.FeatureRecord]
        self.languages = [list(lang.FeatureIndex) for _, lang in languages(table)]
        if "GDEF" in font:
            gdef = font["GDEF"].table
            if gdef.Version < 0x00010002 or gdef.MarkGlyphSetsDef is None:
                gdef.Version = 0x00010002
                gdef.MarkGlyphSetsDef = otTables.MarkGlyphSetsDef()
                gdef.MarkGlyphSetsDef.MarkSetTableFormat, gdef.MarkGlyphSetsDef.Coverage = 1, []
            self.sets = len(gdef.MarkGlyphSetsDef.Coverage)
        else:
            self.sets = 0
        self.kerning, self.anchors, self.stacked = {}, {}, collections.defaultdict(dict)
        self.stack_scripts = set()

    def build(self):
        font, table = self.font, self.font["GPOS"].table
        del table.LookupList.Lookup[self.start[0]:]
        del table.FeatureList.FeatureRecord[self.start[1]:]
        for record, lookups in zip(table.FeatureList.FeatureRecord, self.lookups):
            record.Feature.LookupListIndex = list(lookups)
            record.Feature.LookupCount = len(lookups)
        for (_, lang), indexes in zip(languages(table), self.languages):
            lang.FeatureIndex, lang.FeatureCount = list(indexes), len(indexes)
        sets = font["GDEF"].table.MarkGlyphSetsDef if "GDEF" in font else None
        if sets is not None:
            del sets.Coverage[self.sets:]
        glyph_map = font.getReverseGlyphMap(rebuild=True)
        order = font.getGlyphOrder()
        features = []
        if self.kerning:
            pairs = {(order[a], order[b]): (otl.buildValue({"XAdvance": value}), None) for (a, b), value in self.kerning.items()}
            table.LookupList.Lookup.append(otl.buildLookup(otl.buildPairPosGlyphs(pairs, glyph_map), flags=IGNORE_MARKS))
            features.append(("kern", None, [len(table.LookupList.Lookup) - 1]))
        if self.anchors:
            by_mark = collections.defaultdict(dict)
            for (base, mark), (x, y) in self.anchors.items():
                by_mark[order[mark]][order[base]] = {0: otl.buildAnchor(round(x), round(y))}
            subtables = [
                otl.buildMarkBasePosSubtable({mark: (0, otl.buildAnchor(0, 0))}, bases, glyph_map)
                for mark, bases in sorted(by_mark.items())
            ]
            table.LookupList.Lookup.append(otl.buildLookup(subtables))
            features.append(("mark", None, [len(table.LookupList.Lookup) - 1]))
        for script in sorted(self.stack_scripts):
            by_mark = collections.defaultdict(dict)
            for (first, second), (x, y) in self.stacked.get(script, {}).items():
                by_mark[order[second]][order[first]] = {0: otl.buildAnchor(round(x), round(y))}
            # A mark skips the marks that it does not stack on: one lookup for each set of them,
            # whose filter also holds the marks that it attaches, as a lookup passes over the
            # glyphs outside its filter.
            groups = collections.defaultdict(list)
            for mark, firsts in sorted(by_mark.items()):
                groups[frozenset(firsts)].append(mark)
            built = []
            for firsts, group in sorted(groups.items(), key=lambda item: sorted(item[1])):
                if sets is None:
                    gdef = newTable("GDEF")
                    gdef.table = otTables.GDEF()
                    gdef.table.Version = 0x00010002
                    gdef.table.GlyphClassDef = None
                    gdef.table.AttachList = None
                    gdef.table.LigCaretList = None
                    gdef.table.MarkAttachClassDef = None
                    gdef.table.MarkGlyphSetsDef = otTables.MarkGlyphSetsDef()
                    gdef.table.MarkGlyphSetsDef.MarkSetTableFormat = 1
                    gdef.table.MarkGlyphSetsDef.Coverage = []
                    font["GDEF"] = gdef
                    sets = gdef.table.MarkGlyphSetsDef
                sets.Coverage.append(otl.buildCoverage(firsts | set(group), glyph_map))
                subtables = [mark_to_mark(mark, by_mark[mark], glyph_map) for mark in group]
                built.append(otl.buildLookup(subtables, markFilterSet=len(sets.Coverage) - 1))
            # A mark takes the place that its first mark has when its lookup runs, so the
            # lookups run again until marks stacked `STACK_PASSES` deep stand on their places.
            lookups = []
            for passes in range(STACK_PASSES if built else 0):
                for lookup in built:
                    table.LookupList.Lookup.append(copy.deepcopy(lookup) if passes else lookup)
                    lookups.append(len(table.LookupList.Lookup) - 1)
            features.append(("mkmk", script, lookups))
        if sets is not None:
            sets.MarkSetCount = len(sets.Coverage)
        table.LookupList.LookupCount = len(table.LookupList.Lookup)
        arabic = {
            index for script in table.ScriptList.ScriptRecord if script.ScriptTag == "arab"
            for lang in [script.Script.DefaultLangSys, *[r.LangSys for r in script.Script.LangSysRecord]] if lang is not None
            for index in lang.FeatureIndex
        }
        for tag, only, lookups in features:
            extended, copies, new = set(), {}, None
            for script, lang in languages(table):
                if script == "arab" or only is not None and script != only:
                    continue
                # HarfBuzz takes only the first feature of a tag in a language system.
                own = next((index for index in lang.FeatureIndex if table.FeatureList.FeatureRecord[index].FeatureTag == tag), None)
                if own is not None and own in arabic:
                    continue
                if own is None:
                    if new is None:
                        new = add_feature(table, tag, lookups)
                    lang.FeatureIndex.append(new)
                    lang.FeatureCount = len(lang.FeatureIndex)
                elif only is None:
                    if own not in extended:
                        feature = table.FeatureList.FeatureRecord[own].Feature
                        feature.LookupListIndex += lookups
                        feature.LookupCount = len(feature.LookupListIndex)
                        extended.add(own)
                else:
                    # The feature may serve other scripts too, so this script takes a copy of it,
                    # whose own mark-to-mark lookups give way to the Office face's places.
                    if own not in copies:
                        kept = [index for index in table.FeatureList.FeatureRecord[own].Feature.LookupListIndex
                                if not is_mark_to_mark(table.LookupList.Lookup[index])]
                        copies[own] = add_feature(table, tag, [*kept, *lookups])
                    lang.FeatureIndex[lang.FeatureIndex.index(own)] = copies[own]
        table.FeatureList.FeatureCount = len(table.FeatureList.FeatureRecord)


def languages(table):
    """(script tag, language system) of each language system of a `GPOS` table."""
    for record in table.ScriptList.ScriptRecord:
        for lang in [record.Script.DefaultLangSys, *[r.LangSys for r in record.Script.LangSysRecord]]:
            if lang is not None:
                yield record.ScriptTag, lang


def add_feature(table, tag, lookups):
    """Appends a feature of `tag` with `lookups` to the table; returns its index."""
    feature = otTables.Feature()
    feature.FeatureParams = None
    feature.LookupListIndex, feature.LookupCount = list(lookups), len(lookups)
    record = otTables.FeatureRecord()
    record.FeatureTag, record.Feature = tag, feature
    table.FeatureList.FeatureRecord.append(record)
    return len(table.FeatureList.FeatureRecord) - 1


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    out, office_dir, faces = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(out, exist_ok=True)
    office = own_vdmx.office_faces(office_dir)
    for path in faces:
        font = TTFont(path)
        theirs_face = office.get(own_vdmx.names(font))
        if theirs_face is None:
            print(f"{os.path.basename(path)}: no Office face of its family and style", flush=True)
            continue
        office_path = theirs_face.path
        theirs_face = TTFont(office_path)
        copy_tables(font, theirs_face)
        thresholds = set_ltsh(font, theirs_face)
        classes = set_classes(font, theirs_face)
        scripts = add_scripts(font, theirs_face)
        theirs = cached(shaper(compiled(theirs_face))[0])
        pair_texts, marks, stacks = kern_texts(path, office_path), mark_texts(font, theirs_face), stack_texts(font, office_path, path)
        cmap = font.getBestCmap()
        order = {name: index for index, name in enumerate(font.getGlyphOrder())}
        nominal = {code: order[name] for code, name in cmap.items() if name in order}
        mark_glyphs = {index for name, index in order.items() if gdef_class(font, name) == 3}
        script_tag = script_tags(font)
        across = across_texts(pair_texts, theirs)
        scripts_of_pairs = pair_scripts(font)
        pair_marks = sorted(code for code in set(font.getBestCmap()) & set(theirs_face.getBestCmap()) if unicodedata.category(chr(code)) in ("Mn", "Me"))
        theirs_in = {tag: cached(shaper(compiled(theirs_face), script)[0]) for tag, script in scripts_of_pairs.items()}
        ours, _ = shaper(compiled(font))
        across_before = differing_across(across, theirs, ours)
        skipping = skip_marks_in_kerning(font["GPOS"].table)
        added = Added(font)
        ours, _ = shaper(compiled(font))
        kerning, moved = differing_kerning(pair_texts, theirs, ours), differing_marks(marks, theirs, ours, mark_glyphs)
        before = (len(kerning), len(moved), differing_stacks(stacks, theirs, ours, mark_glyphs, script_tag, nominal)[2])
        added.kerning, added.anchors = dict(kerning), dict(moved)
        for _ in range(CORRECTIONS + 1):
            added.build()
            ours, _ = shaper(compiled(font))
            for key, value in differing_kerning(pair_texts, theirs, ours).items():
                added.kerning[key] = added.kerning.get(key, 0) + value
            left = differing_marks(marks, theirs, ours, mark_glyphs)
            for key, (dx, dy) in left.items():
                x, y = added.anchors.get(key, (0, 0))
                added.anchors[key] = (x + dx, y + dy)
        added.build()
        data = compiled(font)
        office_pairs, pairs_before = office_stacks(pair_marks, theirs_in, {tag: shaper(data, script)[0] for tag, script in scripts_of_pairs.items()}, mark_glyphs, scripts_of_pairs)
        added.stack_scripts = set(scripts_of_pairs)
        for script, pairs in office_pairs.items():
            added.stacked[script].update(pairs)
        for _ in range(STACK_ROUNDS):
            added.build()
            ours, _ = shaper(compiled(font))
            stacked, by_letter, _ = differing_stacks(stacks, theirs, ours, mark_glyphs, script_tag, nominal)
            for script, pairs in stacked.items():
                added.stacked[script].update(pairs)
            added.anchors.update(by_letter)
        added.build()
        ours, _ = shaper(compiled(font))
        data = compiled(font)
        pairs_after = office_stacks(pair_marks, theirs_in, {tag: shaper(data, script)[0] for tag, script in scripts_of_pairs.items()}, mark_glyphs, scripts_of_pairs)[1]
        after = (
            len(differing_kerning(pair_texts, theirs, ours)),
            len(differing_marks(marks, theirs, ours, mark_glyphs)),
            differing_stacks(stacks, theirs, ours, mark_glyphs, script_tag, nominal)[2],
        )
        font.save(os.path.join(out, os.path.basename(path)))
        print(
            f"{os.path.basename(path)}: {', '.join(t for t in COPIED if t in theirs_face)} taken; {thresholds} LTSH thresholds; {classes} glyph classes; {scripts} GPOS scripts copied from DFLT; "
            f"kerned pairs that differ {before[0]} -> {after[0]} of {len(pair_texts)}; "
            f"{skipping} kerning lookups skip marks, kerned pairs with a mark between that differ {across_before} -> "
            f"{differing_across(across, theirs, ours)} of {len(across)}; "
            f"letter and mark texts that differ {before[1]} -> {after[1]} of {len(marks)}; "
            f"letters with two marks that differ {before[2]} -> {after[2]} of {len(stacks)}; "
            f"pairs of marks alone that differ {pairs_before} -> {pairs_after} "
            f"of {2 * len(pair_marks) ** 2} in each of {len(scripts_of_pairs)} scripts",
            flush=True,
        )


if __name__ == "__main__":
    main()
