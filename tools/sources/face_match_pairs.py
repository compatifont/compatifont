#!/usr/bin/env python3
"""Runs `cargo xtask face-match` on each free font of the manifest against its Office font.

Step 4 of the face match plan of F-Office: the Rust tool on the
pairs that `sanity.py` compared in step 2, a check that both give the same counts in the kinds
that both read, and the tables of the kinds that only the tool reads (the hinted widths, the
`VDMX` heights, the ligatures, the other forms, the math values, the shaped glyphs, the `kern`
table, the selection values and the other line values).

Usage:
  face_match_pairs.py run MANIFEST ROOT OFFICE_FOLDER XTASK OUT_DIR [--jobs N]
  face_match_pairs.py collect MANIFEST OUT_DIR
  face_match_pairs.py check OUT_DIR/pairs.tsv SANITY.tsv
  face_match_pairs.py tables OUT_DIR/pairs.tsv SANITY.tsv

`run` calls `XTASK face-match OFFICE FREE --json --counts-only` for each file of the manifest
`tools/sources/open-fonts.toml` that names an Office font: the file in `ROOT/<folder>` with the
Office font in `OFFICE_FOLDER` (the target font folder of `word-win`), N pairs at a time. It
keeps each report as `OUT_DIR/<release>/<file>.json` and one row per pair in
`OUT_DIR/pairs.tsv`. The reports hold counts, places and gaps, never a value of a face.
`collect` writes `pairs.tsv` again from the reports that `run` kept.
`check` compares the counts of `pairs.tsv` with the output of `sanity.py manifest` and prints
each pair whose counts differ, then a summary line; it exits 1 when a pair of equal units per
em differs. `tables` prints the Markdown tables of the kinds that only the tool reads, with
the family and style names of `sanity.py`'s output.
"""

import argparse
import json
import subprocess
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

KINDS = ['characters', 'advance', 'box', 'kerning', 'kern-table', 'line-values', 'selection',
         'pixel-heights', 'bi-level', 'device-width', 'ligatures', 'forms', 'math', 'shaping']

# The kerning kind's place of the face's kerning source, which `sanity.py` does not count.
SOURCE_PLACE = 'source is GPOS'

# The tool's names of the line values that `sanity.py` compares, by `sanity.py`'s names.
LINE_NAMES = {
    'head.unitsPerEm': 'units per em',
    'hhea.ascent': 'hhea ascender',
    'hhea.descent': 'hhea descender',
    'hhea.lineGap': 'hhea line gap',
    'OS/2.usWinAscent': 'OS/2 win ascent',
    'OS/2.usWinDescent': 'OS/2 win descent',
    'OS/2.sTypoAscender': 'OS/2 typo ascender',
    'OS/2.sTypoDescender': 'OS/2 typo descender',
    'OS/2.sTypoLineGap': 'OS/2 typo line gap',
}

COLUMNS = (['release', 'file', 'office', 'exit', 'seconds', 'units_per_em_differ']
           + [f'{kind}_{field}' for kind in KINDS
              for field in ('compared', 'differ', 'largest', 'one_face')]
           + ['kerning_pairs_differ', 'kerning_pairs_largest', 'kerning_source_differs',
              'cp1252_differ', 'cp1252_largest', 'line_values_differ', 'shared_lines_differ'])


def code_page_1252():
    """The printable characters of code page 1252, as `sanity.py` takes them."""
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


def pairs(manifest, root, office_folder):
    """Each pair of the manifest: its release, file, Office font name and both face paths."""
    with open(manifest, 'rb') as handle:
        releases = tomllib.load(handle)['release']
    for release in releases:
        for entry in release['files']:
            if not entry.get('office'):
                continue
            name, _, number = entry['office'].partition('#')
            office = str(Path(office_folder) / name) + (f'#{number}' if number else '')
            free = str(Path(root) / release['folder'] / entry['file'])
            yield release['id'], entry['file'], entry['office'], office, free


def largest(differences):
    """The largest gap of some differences, 0 when none has a gap."""
    gaps = [d['gap'] for d in differences if d['gap'] is not None]
    return max(gaps, default=0)


def row_of(release, file, office, code, report):
    """The row of one pair from its report."""
    row = {'release': release, 'file': file, 'office': office, 'exit': code,
           'seconds': f'{report.get("seconds", 0):.1f}',
           'units_per_em_differ': 'yes' if report.get('units_per_em_differ') else 'no'}
    by_kind = {kind['kind']: kind for kind in report.get('kinds', [])}
    for kind in KINDS:
        found = by_kind.get(kind, {})
        row[f'{kind}_compared'] = found.get('compared', '')
        row[f'{kind}_differ'] = found.get('differ', '')
        row[f'{kind}_largest'] = largest(found.get('differences', [])) if found else ''
        row[f'{kind}_one_face'] = found.get('without_gap', '')
    kerning = by_kind.get('kerning', {}).get('differences', [])
    pair_differences = [d for d in kerning if d['place'] != SOURCE_PLACE]
    row['kerning_pairs_differ'] = len(pair_differences)
    row['kerning_pairs_largest'] = largest(pair_differences)
    row['kerning_source_differs'] = 'yes' if len(pair_differences) < len(kerning) else 'no'
    advance = by_kind.get('advance', {}).get('differences', [])
    in_page = [d for d in advance if int(d['place'].removeprefix('U+'), 16) in CP1252]
    row['cp1252_differ'] = len(in_page)
    row['cp1252_largest'] = largest(in_page)
    lines = [d['place'] for d in by_kind.get('line-values', {}).get('differences', [])]
    row['line_values_differ'] = ','.join(lines) or '-'
    shared = [name for name, tool in LINE_NAMES.items() if tool in lines]
    if report.get('units_per_em_differ'):
        shared = ['head.unitsPerEm']
    row['shared_lines_differ'] = ','.join(shared) or '-'
    return row


def run_one(xtask, out_dir, pair):
    """Runs the tool on one pair and returns its row."""
    release, file, office_name, office, free = pair
    command = [xtask, 'face-match', office, free, '--json', '--counts-only']
    done = subprocess.run(command, capture_output=True, text=True, check=False)
    if done.returncode not in (0, 1):
        print(f'{release}\t{file}\texit {done.returncode}', file=sys.stderr, flush=True)
        return row_of(release, file, office_name, done.returncode, {})
    report = json.loads(done.stdout)
    folder = Path(out_dir) / release
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f'{file}.json').write_text(done.stdout, encoding='utf-8')
    row = row_of(release, file, office_name, done.returncode, report)
    print(f'{release}\t{file}\t{report["differences"]} differences\t{row["seconds"]} s',
          flush=True)
    return row


def write_rows(out_dir, rows):
    """Writes `pairs.tsv` and prints its count; 1 when a face could not be read."""
    out = Path(out_dir) / 'pairs.tsv'
    with open(out, 'w', encoding='utf-8') as handle:
        handle.write('\t'.join(COLUMNS) + '\n')
        for row in rows:
            handle.write('\t'.join(str(row[column]) for column in COLUMNS) + '\n')
    failed = sum(1 for row in rows if row['exit'] not in (0, 1))
    print(f'{len(rows)} pairs written to {out}, {failed} unreadable')
    return 1 if failed else 0


def run(args):
    """Runs the tool on every pair and writes `pairs.tsv`."""
    found = list(pairs(args.manifest, args.root, args.office_folder))
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        rows = list(pool.map(lambda pair: run_one(args.xtask, args.out_dir, pair), found))
    return write_rows(args.out_dir, rows)


def collect(args):
    """Writes `pairs.tsv` again from the kept reports."""
    rows = []
    for release, file, office_name, _, _ in pairs(args.manifest, '.', '.'):
        path = Path(args.out_dir) / release / f'{file}.json'
        if not path.exists():
            rows.append(row_of(release, file, office_name, 2, {}))
            continue
        report = json.loads(path.read_text(encoding='utf-8'))
        rows.append(row_of(release, file, office_name, 0 if report['match'] else 1, report))
    return write_rows(args.out_dir, rows)


def read_tsv(path):
    """The rows of a tab-separated file with a header line."""
    with open(path, encoding='utf-8') as handle:
        header = handle.readline().rstrip('\n').split('\t')
        return [dict(zip(header, line.rstrip('\n').split('\t'))) for line in handle]


def number(text):
    """A count or a gap of a table as a number; an empty field is 0."""
    return float(text) if text not in ('', '-') else 0.0


def disagreements(tool, sanity):
    """The kinds in which the tool's counts of one pair differ from those of `sanity.py`."""
    expected = {
        'characters differ': (tool['characters_differ'],
                              int(sanity['only_office']) + int(sanity['only_free'])),
        'advance compared': (tool['advance_compared'], sanity['advance_compared']),
        'advance differ': (tool['advance_differ'], sanity['advance_differ']),
        'advance largest': (tool['advance_largest'], sanity['advance_largest']),
        'code page 1252 differ': (tool['cp1252_differ'], sanity['cp1252_differ']),
        'code page 1252 largest': (tool['cp1252_largest'], sanity['cp1252_largest']),
        'box compared': (tool['box_compared'], sanity['bbox_compared']),
        'box differ': (tool['box_differ'], sanity['bbox_differ']),
        'box largest': (tool['box_largest'], sanity['bbox_largest']),
        'kerning pairs compared': (number(tool['kerning_compared']) - 1,
                                   sanity['kerning_compared']),
        'kerning pairs differ': (tool['kerning_pairs_differ'], sanity['kerning_differ']),
        'kerning pairs largest': (tool['kerning_pairs_largest'], sanity['kerning_largest']),
    }
    found = [name for name, (a, b) in expected.items() if number(str(a)) != number(str(b))]
    tool_lines = set(tool['shared_lines_differ'].split(',')) - {'-'}
    sanity_lines = set(sanity['lines_differ'].split(',')) - {'-'}
    if tool_lines != sanity_lines:
        found.append('line values')
    return found


def check(args):
    """Compares the tool's counts with those of `sanity.py`."""
    sanity = {(row['release'], row['file']): row for row in read_tsv(args.sanity)}
    agree = scaled = 0
    differ = []
    for tool in read_tsv(args.pairs):
        other = sanity.get((tool['release'], tool['file']))
        if other is None:
            differ.append((tool, ['missing in the sanity table']))
            continue
        if tool['units_per_em_differ'] == 'yes':
            scaled += 1
            continue
        found = disagreements(tool, other)
        if found:
            differ.append((tool, found))
        else:
            agree += 1
    for tool, found in differ:
        print(f'{tool["release"]}\t{tool["file"]}\t{", ".join(found)}')
    print(f'{agree} pairs agree in every shared kind, {len(differ)} differ, {scaled} have '
          f'other units per em (the tool stops there; sanity.py scales)')
    return 1 if differ else 0


def share(row, kind):
    """`differ of compared` of one kind of a row, with the largest gap and the places that one
    face lacks."""
    compared = row[f'{kind}_compared']
    if compared == '':
        return '-'
    differ = int(row[f'{kind}_differ'])
    one_face = int(row[f'{kind}_one_face'] or 0)
    text = f'{differ:,} of {int(compared):,}'
    if differ > one_face:
        text += f', {row[f"{kind}_largest"]}'
    if one_face:
        text += f', {one_face:,} in one face only'
    return text


def tables(args):
    """Prints the Markdown tables of the kinds that only the tool reads: one table per Office
    family, one row per free font file, with the family and style names of `sanity.py`'s
    table. The pairs of other units per em, where the tool stops, are named after them."""
    rows = read_tsv(args.pairs)
    names = {(row['release'], row['file']): row for row in read_tsv(args.sanity)}
    families = []
    for row in rows:
        family = names[(row['release'], row['file'])]['office_family']
        if family not in families and row['units_per_em_differ'] == 'no':
            families.append(family)
    shared = set(LINE_NAMES.values())
    for family in families:
        print(f'#### {family}\n')
        print('| Office style | Free font | Release | Device widths | Bi-level advances | VDMX '
              'heights | Kern table pairs | Ligatures | Forms | Math | Shaping | Selection '
              '| Other line values that differ |')
        print('|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|')
        for row in rows:
            named = names[(row['release'], row['file'])]
            if named['office_family'] != family or row['units_per_em_differ'] == 'yes':
                continue
            other = [name for name in row['line_values_differ'].split(',')
                     if name != '-' and name not in shared]
            other_text = ', '.join(other) if len(other) <= 3 else f'{len(other)} values'
            cells = [share(row, kind) for kind in ('device-width', 'bi-level', 'pixel-heights',
                                                   'kern-table', 'ligatures', 'forms', 'math',
                                                   'shaping', 'selection')]
            print(f'| {named["office_style"]} | {row["file"]} | {row["release"]} | '
                  + ' | '.join(cells) + f' | {other_text or "none"} |')
        print()
    scaled = [row['file'] for row in rows if row['units_per_em_differ'] == 'yes']
    print(f'Other units per em, not compared further ({len(scaled)} files): '
          + ', '.join(scaled) + '.')
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest='command', required=True)
    command = commands.add_parser('run')
    for name in ('manifest', 'root', 'office_folder', 'xtask', 'out_dir'):
        command.add_argument(name)
    command.add_argument('--jobs', type=int, default=4)
    command.set_defaults(go=run)
    command = commands.add_parser('collect')
    command.add_argument('manifest')
    command.add_argument('out_dir')
    command.set_defaults(go=collect)
    command = commands.add_parser('check')
    command.add_argument('pairs')
    command.add_argument('sanity')
    command.set_defaults(go=check)
    command = commands.add_parser('tables')
    command.add_argument('pairs')
    command.add_argument('sanity')
    command.set_defaults(go=tables)
    args = parser.parse_args()
    return args.go(args)


if __name__ == '__main__':
    sys.exit(main())
