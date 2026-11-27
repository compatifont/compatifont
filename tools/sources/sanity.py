#!/usr/bin/env python3
"""Compares an Office font with a free font, by character, and prints counts and gaps only.

Step 2 of the face match survey: the first comparison, before the layout engine's own
`face-match` command, and later its independent check. It reads both faces with fontTools and
compares, by Unicode character:

- the characters that each face maps (its best `cmap` subtable);
- the advance of each character that both map, and among them the printable characters of
  code page 1252, the characters of a Latin document;
- the bounding box of each such character's glyph (`glyf` header, or the outline's bounds for
  CFF); with `--placed-boxes`, the box of the glyph's points (off-curve points too, components
  placed), moved by the `hmtx` left side bearing less the header's least x, as a layout engine
  that draws by the glyphs' points places an outline;
- the pair kerning that a layout engine of OpenType takes: the `kern` feature of `GPOS` for the
  default language of the Latin script, or else of the default script, where the first subtable
  of a lookup that covers a pair gives its value; otherwise the horizontal format 0 subtables of
  the `kern` table. Pairs are compared when both characters are mapped by both faces;
- the line values: units per em, the `hhea` ascender, descender and line gap, and the `OS/2`
  win ascent and descent and typo ascender, descender and line gap.

When the units per em differ, the values are compared in em, and each gap is given in the
Office font's units. It prints, for each kind, how many values it compared, how many differ and
the largest gap, and the names of the line values that differ, never a value of either face.

Usage:
  sanity.py pair OFFICE FREE [--placed-boxes]
  sanity.py manifest MANIFEST ROOT OFFICE_FOLDER OUT.tsv [--placed-boxes]
  sanity.py tables OUT.tsv
  sanity.py header-boxes FONT...

`OFFICE` is a font file, and `FILE#N` the face N of a collection. `manifest` compares each file
of the manifest `tools/sources/open-fonts.toml` that names an Office font: the file in
`ROOT/<folder>` with the Office font in `OFFICE_FOLDER` (the target font folder of `word-win`).
`tables` prints the Markdown tables of its output, one for each Office family, with the gaps
in the Office font's units. `header-boxes` counts, for each TrueType face, the mapped
characters whose glyph header box is not the box of the glyph's points (off-curve points too,
components placed), which a layout engine that draws by the points takes as a glyph's ink, and names them.
Run it with `uv run --offline --with fonttools python -I -B`.
"""

import argparse
import sys
import tomllib
from fractions import Fraction
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

LATIN = 'latn'
DEFAULT = 'DFLT'
LINE_VALUES = [
    ('hhea', 'ascent'), ('hhea', 'descent'), ('hhea', 'lineGap'),
    ('OS/2', 'usWinAscent'), ('OS/2', 'usWinDescent'),
    ('OS/2', 'sTypoAscender'), ('OS/2', 'sTypoDescender'), ('OS/2', 'sTypoLineGap'),
]
KINDS = ['advance', 'cp1252', 'bbox', 'kerning']


def code_page_1252():
    """The printable characters of code page 1252."""
    found = set()
    for byte in range(0x20, 0x100):
        try:
            character = bytes([byte]).decode('cp1252')
        except UnicodeDecodeError:
            continue
        if byte != 0x7F:
            found.add(ord(character))
    return found


CP1252 = code_page_1252()


def open_face(spec):
    """The face of `spec`: a file, or `FILE#N` for face N of a collection."""
    path, _, number = str(spec).partition('#')
    if number:
        return TTFont(path, fontNumber=int(number), lazy=True)
    return TTFont(path, lazy=True)


class Face:
    """The values of one face that the comparison reads, by Unicode character."""

    def __init__(self, spec, placed=False):
        font = open_face(spec)
        self.name = (font['name'].getBestFamilyName(), font['name'].getBestSubFamilyName())
        self.units = font['head'].unitsPerEm
        self.cmap = font.getBestCmap() or {}
        metrics = font['hmtx'].metrics
        self.advance = {c: metrics[g][0] for c, g in self.cmap.items() if g in metrics}
        self.bbox = placed_boxes(font, self.cmap) if placed else boxes(font, self.cmap)
        self.kerning, self.source = kerning(font, self.cmap)
        self.lines = {}
        for table, field in LINE_VALUES:
            if table in font:
                self.lines[f'{table}.{field}'] = getattr(font[table], field)


def boxes(font, cmap):
    """The bounding box of each character's glyph, or None for a glyph without an outline."""
    found = {}
    if 'glyf' in font:
        glyf = font['glyf']
        for character, name in cmap.items():
            glyph = glyf[name]
            found[character] = (None if glyph.numberOfContours == 0 else
                                (glyph.xMin, glyph.yMin, glyph.xMax, glyph.yMax))
        return found
    glyphs = font.getGlyphSet()
    for character, name in cmap.items():
        pen = BoundsPen(glyphs)
        glyphs[name].draw(pen)
        found[character] = pen.bounds
    return found


def placed_boxes(font, cmap):
    """The box of each character's glyph as a layout engine that draws by the points places it: the box of its
    points, moved by the left side bearing less the header's least x; None without an outline.
    A face without TrueType outlines keeps the outline's bounds."""
    if 'glyf' not in font:
        return boxes(font, cmap)
    glyf = font['glyf']
    metrics = font['hmtx'].metrics
    found = {}
    for character, name in cmap.items():
        glyph = glyf[name]
        coordinates = [] if glyph.numberOfContours == 0 else glyph.getCoordinates(glyf)[0]
        if len(coordinates) == 0:
            found[character] = None
            continue
        shift = metrics[name][1] - glyph.xMin
        xs = [x for x, _ in coordinates]
        ys = [y for _, y in coordinates]
        found[character] = (min(xs) + shift, min(ys), max(xs) + shift, max(ys))
    return found


def kern_lookups(font):
    """The lookup indices of the `kern` feature of `GPOS` for the default language of the
    Latin script, or else of the default script."""
    if 'GPOS' not in font or font['GPOS'].table.ScriptList is None:
        return []
    table = font['GPOS'].table
    scripts = {record.ScriptTag: record.Script for record in table.ScriptList.ScriptRecord}
    for tag in (LATIN, DEFAULT):
        script = scripts.get(tag)
        if script is None:
            continue
        if script.DefaultLangSys is None:
            return []
        indices = set()
        for index in script.DefaultLangSys.FeatureIndex:
            record = table.FeatureList.FeatureRecord[index]
            if record.FeatureTag == 'kern':
                indices.update(record.Feature.LookupListIndex)
        return sorted(indices)
    return []


def pair_subtables(lookup):
    """The pair positioning subtables of a lookup, also inside extension subtables."""
    for subtable in lookup.SubTable:
        if lookup.LookupType == 9:
            subtable = subtable.ExtSubTable
        if getattr(subtable, 'LookupType', lookup.LookupType) == 2:
            yield subtable


def x_advance(record):
    """The horizontal advance adjustment of a value record, 0 when it has none."""
    return getattr(record, 'XAdvance', 0) or 0 if record is not None else 0


def lookup_pairs(subtables, glyphs):
    """`{(left, right): value}` of one lookup, by glyph name: the first subtable that covers a
    pair gives its value. Pairs of value 0 are left out."""
    values, claimed_pairs, claimed_lefts = {}, set(), set()
    for subtable in subtables:
        lefts = subtable.Coverage.glyphs
        if subtable.Format == 1:
            for left, pair_set in zip(lefts, subtable.PairSet):
                if left in claimed_lefts:
                    continue
                for record in pair_set.PairValueRecord:
                    pair = (left, record.SecondGlyph)
                    if pair in claimed_pairs:
                        continue
                    claimed_pairs.add(pair)
                    value = x_advance(record.Value1)
                    if value:
                        values[pair] = value
        elif subtable.Format == 2:
            first = subtable.ClassDef1.classDefs
            second = subtable.ClassDef2.classDefs
            members = {}
            for glyph in glyphs:
                members.setdefault(second.get(glyph, 0), []).append(glyph)
            for left in lefts:
                if left in claimed_lefts:
                    continue
                row = subtable.Class1Record[first.get(left, 0)].Class2Record
                for class2, record in enumerate(row):
                    value = x_advance(record.Value1)
                    if not value:
                        continue
                    for right in members.get(class2, []):
                        pair = (left, right)
                        if pair not in claimed_pairs:
                            values[pair] = value
            claimed_lefts.update(lefts)
    return values


def kerning(font, cmap):
    """`({(left, right): value}, source)`: the nonzero pair kerning by character, from the
    source that a layout engine of OpenType takes."""
    by_glyph = {}
    for character, name in cmap.items():
        by_glyph.setdefault(name, []).append(character)
    glyphs = sorted(by_glyph)
    totals = {}
    lookups = kern_lookups(font)
    if lookups:
        source = 'GPOS'
        lookup_list = font['GPOS'].table.LookupList.Lookup
        for index in lookups:
            for pair, value in lookup_pairs(pair_subtables(lookup_list[index]), glyphs).items():
                totals[pair] = totals.get(pair, 0) + value
    elif 'kern' in font:
        source = 'kern'
        for subtable in font['kern'].kernTables:
            coverage = getattr(subtable, 'coverage', 1)
            horizontal = bool(coverage & 1)
            cross_stream = bool(coverage & 4)
            if getattr(subtable, 'format', 0) != 0 or not horizontal or cross_stream:
                continue
            for pair, value in subtable.kernTable.items():
                totals[pair] = totals.get(pair, 0) + value
    else:
        source = 'none'
    found = {}
    for (left, right), value in totals.items():
        if not value:
            continue
        for a in by_glyph.get(left, []):
            for b in by_glyph.get(right, []):
                found[(a, b)] = value
    return found, source


class Count:
    """How many values of one kind were compared and differ, and the largest gap."""

    def __init__(self):
        self.compared = 0
        self.differ = 0
        self.largest = Fraction(0)
        self.at = None

    def add(self, gap, where):
        self.compared += 1
        if gap:
            self.differ += 1
            if abs(gap) > self.largest:
                self.largest, self.at = abs(gap), where


def gap(office_value, free_value, office, free):
    """The difference of two values in the Office font's units, exact."""
    return Fraction(office_value) - Fraction(free_value) * office.units / free.units


def box_gap(office_box, free_box, office, free):
    """The largest difference of two bounding boxes' edges, or a gap of 1 when only one of the
    two glyphs has an outline."""
    if office_box is None or free_box is None:
        return Fraction(0) if office_box is free_box else Fraction(1)
    return max(abs(gap(a, b, office, free)) for a, b in zip(office_box, free_box))


def compare(office_spec, free_spec, placed=False):
    """The counts and gaps of one pair, as a dictionary."""
    office, free = Face(office_spec, placed), Face(free_spec, placed)
    common = sorted(set(office.cmap) & set(free.cmap))
    counts = {kind: Count() for kind in KINDS}
    for character in common:
        if character in office.advance and character in free.advance:
            difference = gap(office.advance[character], free.advance[character], office, free)
            counts['advance'].add(difference, character)
            if character in CP1252:
                counts['cp1252'].add(difference, character)
        counts['bbox'].add(box_gap(office.bbox[character], free.bbox[character], office, free),
                           character)
    both = set(common)
    pairs = {pair for pair in set(office.kerning) | set(free.kerning)
             if pair[0] in both and pair[1] in both}
    for pair in sorted(pairs):
        counts['kerning'].add(gap(office.kerning.get(pair, 0), free.kerning.get(pair, 0),
                                  office, free), pair[0])
    lines = sorted(name for name in set(office.lines) | set(free.lines)
                   if name not in office.lines or name not in free.lines
                   or gap(office.lines[name], free.lines[name], office, free))
    if office.units != free.units:
        lines.insert(0, 'head.unitsPerEm')
    return {
        'office_family': office.name[0],
        'office_style': office.name[1],
        'units_per_em_equal': office.units == free.units,
        'only_office': len(set(office.cmap) - set(free.cmap)),
        'only_free': len(set(free.cmap) - set(office.cmap)),
        'cp1252_only_office': len((set(office.cmap) - set(free.cmap)) & CP1252),
        'kerning_sources': f'{office.source}/{free.source}',
        'kerning_pairs_with_one_face_only': len(
            {pair for pair in set(office.kerning) | set(free.kerning)} - pairs),
        'counts': counts,
        'lines_compared': len(LINE_VALUES) + 1,
        'lines_differ': lines,
    }


def rounded(value):
    """A gap as a number with at most two decimals."""
    return f'{float(value):.2f}'.rstrip('0').rstrip('.')


def print_pair(result):
    """The report of one pair: one line for each kind."""
    print('characters\tonly in the Office font: {only_office}\tonly in the free font: '
          '{only_free}\tcode page 1252 only in the Office font: {cp1252_only_office}'
          .format(**result))
    for kind, count in result['counts'].items():
        where = f' (U+{count.at:04X})' if count.at is not None else ''
        print(f'{kind}\t{count.compared} compared\t{count.differ} differ\t'
              f'largest {rounded(count.largest)} units{where}')
    print(f'kerning sources\t{result["kerning_sources"]}\tpairs with a character that one face '
          f'lacks: {result["kerning_pairs_with_one_face_only"]}')
    names = ', '.join(result['lines_differ']) or 'none'
    print(f'line values\t{result["lines_compared"]} compared\t{len(result["lines_differ"])} '
          f'differ\t{names}')


def pair(args):
    """Prints the report of one pair."""
    print_pair(compare(args.office, args.free, args.placed_boxes))
    return 0


COLUMNS = ['release', 'file', 'office', 'office_family', 'office_style', 'units_per_em_equal',
           'only_office', 'only_free',
           'cp1252_only_office'] + [f'{kind}_{field}' for kind in KINDS
                                    for field in ('compared', 'differ', 'largest')] + [
    'kerning_sources', 'kerning_pairs_with_one_face_only', 'lines_differ']


def manifest(args):
    """Compares each file of the manifest that names an Office font, and writes one row each."""
    with open(args.manifest, 'rb') as handle:
        releases = tomllib.load(handle)['release']
    rows = []
    for release in releases:
        for entry in release['files']:
            if not entry.get('office'):
                continue
            free = Path(args.root) / release['folder'] / entry['file']
            office = f'{Path(args.office_folder) / entry["office"].partition("#")[0]}'
            number = entry['office'].partition('#')[2]
            result = compare(office + (f'#{number}' if number else ''), free,
                             args.placed_boxes)
            row = {'release': release['id'], 'file': entry['file'],
                   'office': entry['office']}
            row.update({key: result[key] for key in (
                'office_family', 'office_style', 'units_per_em_equal', 'only_office', 'only_free', 'cp1252_only_office',
                'kerning_sources', 'kerning_pairs_with_one_face_only')})
            for kind, count in result['counts'].items():
                row[f'{kind}_compared'] = count.compared
                row[f'{kind}_differ'] = count.differ
                row[f'{kind}_largest'] = rounded(count.largest)
            row['lines_differ'] = ','.join(result['lines_differ']) or '-'
            rows.append(row)
            print(f'{release["id"]}\t{entry["file"]}\tadvance differ '
                  f'{row["advance_differ"]} of {row["advance_compared"]}', flush=True)
    with open(args.out, 'w', encoding='utf-8') as handle:
        handle.write('\t'.join(COLUMNS) + '\n')
        for row in rows:
            handle.write('\t'.join(str(row[column]) for column in COLUMNS) + '\n')
    print(f'{len(rows)} pairs written to {args.out}')
    return 0


SHORT_NAMES = {
    'head.unitsPerEm': 'units per em', 'hhea.ascent': 'hhea ascent',
    'hhea.descent': 'hhea descent', 'hhea.lineGap': 'hhea line gap',
    'OS/2.usWinAscent': 'win ascent', 'OS/2.usWinDescent': 'win descent',
    'OS/2.sTypoAscender': 'typo ascender', 'OS/2.sTypoDescender': 'typo descender',
    'OS/2.sTypoLineGap': 'typo line gap',
}


def share(row, kind):
    """`differ of compared, largest gap` of one kind of a row."""
    differ = int(row[f'{kind}_differ'])
    text = f'{differ:,} of {int(row[f"{kind}_compared"]):,}'
    return text + (f', {row[f"{kind}_largest"]}' if differ else '')


def tables(args):
    """Prints the Markdown tables of a `manifest` output: one table per Office family, one row
    per free font file."""
    with open(args.tsv, encoding='utf-8') as handle:
        header = handle.readline().rstrip('\n').split('\t')
        rows = [dict(zip(header, line.rstrip('\n').split('\t'))) for line in handle]
    families = []
    for row in rows:
        if row['office_family'] not in families:
            families.append(row['office_family'])
    for family in families:
        print(f'### {family}\n')
        print('| Office style | Free font | Release | Code page 1252 advances | All advances '
              '| Characters only in the Office font / the free font | Boxes | Kerning pairs '
              '(sources) | Line values that differ |')
        print('|---|---|---|---:|---:|---:|---:|---:|---|')
        for row in rows:
            if row['office_family'] != family:
                continue
            lines = [SHORT_NAMES.get(name, name) for name in row['lines_differ'].split(',')
                     if name != '-']
            line_text = ', '.join(lines) if len(lines) <= 3 else f'{len(lines)} of 9'
            print(f'| {row["office_style"]} | {row["file"]} | {row["release"]} '
                  f'| {share(row, "cp1252")} | {share(row, "advance")} '
                  f'| {int(row["only_office"]):,} / {int(row["only_free"]):,} '
                  f'| {share(row, "bbox")} '
                  f'| {share(row, "kerning")} ({row["kerning_sources"]}) '
                  f'| {line_text or "none"} |')
        print()
    return 0


def header_boxes(args):
    """Counts and names the mapped characters whose glyph header box differs from the box of the
    glyph's points, for each face."""
    for spec in args.fonts:
        font = open_face(spec)
        if 'glyf' not in font:
            print(f'{Path(spec).name}\tno TrueType outlines')
            continue
        glyf = font['glyf']
        cmap = font.getBestCmap() or {}
        found = []
        for character, name in sorted(cmap.items()):
            glyph = glyf[name]
            if glyph.numberOfContours == 0:
                continue
            coordinates, _, _ = glyph.getCoordinates(glyf)
            if len(coordinates) == 0:
                continue
            xs = [x for x, _ in coordinates]
            ys = [y for _, y in coordinates]
            points = (min(xs), min(ys), max(xs), max(ys))
            header = (glyph.xMin, glyph.yMin, glyph.xMax, glyph.yMax)
            if points != header:
                found.append(character)
        named = ' '.join(f'U+{c:04X}' for c in found[:12])
        more = f' and {len(found) - 12} more' if len(found) > 12 else ''
        print(f'{Path(spec).name}\t{len(found)} of {len(cmap)} characters\t{named}{more}')
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest='command', required=True)
    command = commands.add_parser('pair')
    command.add_argument('office')
    command.add_argument('free')
    command.add_argument('--placed-boxes', action='store_true')
    command.set_defaults(run=pair)
    command = commands.add_parser('manifest')
    command.add_argument('manifest')
    command.add_argument('root')
    command.add_argument('office_folder')
    command.add_argument('out')
    command.add_argument('--placed-boxes', action='store_true')
    command.set_defaults(run=manifest)
    command = commands.add_parser('tables')
    command.add_argument('tsv')
    command.set_defaults(run=tables)
    command = commands.add_parser('header-boxes')
    command.add_argument('fonts', nargs='+')
    command.set_defaults(run=header_boxes)
    args = parser.parse_args()
    return args.run(args)


if __name__ == '__main__':
    sys.exit(main())
