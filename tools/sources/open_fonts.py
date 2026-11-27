#!/usr/bin/env python3
"""Downloads the free fonts that the manifest `open-fonts.toml` lists, and checks them.

Step 1 of the face match plan of F-Office. Each release of the
manifest goes into a new empty folder of its own, `ROOT/<folder>`, outside every repository. A
release is either one archive, from which only the files that the manifest names are taken, or
single files at their own addresses. Every file is data: nothing in a download is run, and an
archive is read by the exact names of its members, never extracted in full.

Usage:
  open_fonts.py fetch MANIFEST ROOT [--only ID ...]
  open_fonts.py verify MANIFEST [--only ID ...]
  open_fonts.py members URL
  open_fonts.py fill MANIFEST ROOT

- `fetch` downloads each release into `ROOT/<folder>`, which must be missing or empty, checks
  each SHA-256 value that the manifest records, and prints the value of each file whose value the
  manifest leaves empty. It keeps an archive beside the files taken from it. It exits with 1
  on a different value.
- `verify` downloads every address a second time, into memory only, and checks that each file
  has the SHA-256 value of the manifest. It writes no file.
- `members URL` downloads one archive into memory and prints the names of its members.
- `fill` writes the SHA-256 value of each file of `ROOT` whose value the manifest leaves empty
  into the manifest, on the line that names the file's address or member.
"""

import argparse
import hashlib
import io
import re
import sys
import tarfile
import tomllib
import urllib.request
import zipfile
from pathlib import Path

TIMEOUT_SECONDS = 120
LIMIT_BYTES = 200 * 1024 * 1024


def download(url):
    """The bytes at `url`, at most `LIMIT_BYTES`."""
    request = urllib.request.Request(url, headers={'User-Agent': 'font-fetch/1'})
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        body = response.read(LIMIT_BYTES + 1)
    if len(body) > LIMIT_BYTES:
        raise ValueError(f'{url}: larger than {LIMIT_BYTES} bytes')
    return body


def sha256(data):
    """The SHA-256 value of `data` in hexadecimal digits."""
    return hashlib.sha256(data).hexdigest()


class Archive:
    """A zip or tar archive in memory, read by the exact names of its members."""

    def __init__(self, url, data):
        self.url = url
        if zipfile.is_zipfile(io.BytesIO(data)):
            self.zip = zipfile.ZipFile(io.BytesIO(data))
            self.tar = None
        else:
            self.zip = None
            self.tar = tarfile.open(fileobj=io.BytesIO(data), mode='r:*')

    def names(self):
        """The names of the archive's regular files."""
        if self.zip is not None:
            return [info.filename for info in self.zip.infolist() if not info.is_dir()]
        return [member.name for member in self.tar.getmembers() if member.isfile()]

    def read(self, name):
        """The bytes of the regular file `name` of the archive."""
        if self.zip is not None:
            return self.zip.read(name)
        member = self.tar.getmember(name)
        if not member.isfile():
            raise ValueError(f'{self.url}: {name} is not a regular file')
        return self.tar.extractfile(member).read()


def releases(manifest, only):
    """The releases of `manifest`, or those whose `id` is in `only`."""
    with open(manifest, 'rb') as handle:
        table = tomllib.load(handle)
    chosen = [release for release in table['release'] if not only or release['id'] in only]
    unknown = set(only or []) - {release['id'] for release in chosen}
    if unknown:
        raise SystemExit(f'no release {", ".join(sorted(unknown))} in {manifest}')
    return chosen


def file_name(entry):
    """The plain name that a file of a release takes in its folder: its `file`, or for the
    archive the last part of its address."""
    name = entry.get('file') or entry['url'].rsplit('/', 1)[-1]
    if '/' in name or '\\' in name or name in ('', '.', '..'):
        raise ValueError(f'{name!r} is not a plain file name')
    return name


def contents(release):
    """`(entry, bytes)` for each file of `release`, from its archive or its own address."""
    archive = None
    if 'archive' in release:
        data = download(release['archive']['url'])
        yield release['archive'], data
        archive = Archive(release['archive']['url'], data)
    for entry in release['files']:
        if 'member' in entry:
            if archive is None:
                raise ValueError(f'{release["id"]}: a member without an archive')
            yield entry, archive.read(entry['member'])
        else:
            yield entry, download(entry['url'])


def check(release, entry, data, failures):
    """Prints the SHA-256 value of one file and whether it matches the manifest."""
    found = sha256(data)
    recorded = entry.get('sha256', '')
    label = file_name(entry)
    if not recorded:
        state = 'new'
    elif recorded == found:
        state = 'same'
    else:
        state = 'DIFFERS'
        failures.append(f'{release["id"]}/{label}')
    print(f'{release["id"]}\t{label}\t{len(data)}\t{found}\t{state}')


def fetch(args):
    """Downloads each release into a new empty folder of its own."""
    root = Path(args.root).expanduser().resolve()
    failures = []
    for release in releases(args.manifest, args.only):
        folder = (root / release['folder']).resolve()
        if root not in folder.parents:
            raise ValueError(f'{release["folder"]} lies outside {root}')
        if folder.exists() and any(folder.iterdir()):
            raise SystemExit(f'{folder} is not empty: each download goes into an empty folder')
        folder.mkdir(parents=True, exist_ok=True)
        for entry, data in contents(release):
            check(release, entry, data, failures)
            (folder / file_name(entry)).write_bytes(data)
    if failures:
        print('different SHA-256 values: ' + ', '.join(failures), file=sys.stderr)
        return 1
    return 0


def verify(args):
    """Downloads every address again, into memory, and compares the SHA-256 values."""
    failures, empty = [], []
    for release in releases(args.manifest, args.only):
        for entry, data in contents(release):
            check(release, entry, data, failures)
            if not entry.get('sha256'):
                empty.append(release['id'])
    if empty:
        print('releases with empty values: ' + ', '.join(sorted(set(empty))), file=sys.stderr)
    if failures:
        print('different SHA-256 values: ' + ', '.join(failures), file=sys.stderr)
    return 1 if failures or empty else 0


def members(args):
    """Prints the names of the regular files of one archive."""
    for name in sorted(Archive(args.url, download(args.url)).names()):
        print(name)
    return 0


def fill(args):
    """Writes the SHA-256 values of the downloaded files into the manifest's empty fields."""
    root = Path(args.root).expanduser().resolve()
    text = Path(args.manifest).read_text(encoding='utf-8')
    blocks = re.split(r'(?m)^(?=\[\[release\]\]$)', text)
    by_id = {release['id']: release for release in releases(args.manifest, None)}
    written = 0
    for index, block in enumerate(blocks):
        found = re.search(r'(?m)^id = "([^"]+)"$', block)
        if found is None:
            continue
        release = by_id[found.group(1)]
        folder = root / release['folder']
        archive = [release['archive']] if 'archive' in release else []
        for entry in archive + release['files']:
            if entry.get('sha256'):
                continue
            key = entry.get('member') or entry['url']
            value = sha256((folder / file_name(entry)).read_bytes())
            line = re.compile(r'(?m)^(.*"' + re.escape(key) + r'".*?)sha256 = ""')
            block, count = line.subn(lambda m: m.group(1) + f'sha256 = "{value}"', block)
            if count != 1:
                raise SystemExit(f'{release["id"]}: {count} lines name {key}')
            written += 1
        blocks[index] = block
    Path(args.manifest).write_text(''.join(blocks), encoding='utf-8')
    print(f'{written} values written')
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest='command', required=True)
    command = commands.add_parser('fetch')
    command.add_argument('manifest')
    command.add_argument('root')
    command.add_argument('--only', nargs='+')
    command.set_defaults(run=fetch)
    command = commands.add_parser('verify')
    command.add_argument('manifest')
    command.add_argument('--only', nargs='+')
    command.set_defaults(run=verify)
    command = commands.add_parser('members')
    command.add_argument('url')
    command.set_defaults(run=members)
    command = commands.add_parser('fill')
    command.add_argument('manifest')
    command.add_argument('root')
    command.set_defaults(run=fill)
    args = parser.parse_args()
    return args.run(args)


if __name__ == '__main__':
    sys.exit(main())
