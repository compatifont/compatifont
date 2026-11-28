"""coverage_gap.py OFFICE BASE...: the code points that the face OFFICE maps and no face BASE
maps, counted by Unicode script, the largest group first, with the first and last code point of
each group. The scripts Common and Inherited, which hold punctuation, symbols and marks of every
script, are split by Unicode block. Each face is a file, or a face of a collection as `FILE#N`, as
in a recipe. Reads character maps only.

`uv run python3 -I -B tools/coverage_gap.py OFFICE BASE...`
"""

import argparse
import os
import sys
from collections.abc import Iterable, Sequence

from fontTools import unicodedata

# The reader of faces is in `tools/build`, which `python3 -I` leaves off the path of imports.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "build"))
from face_file import open_face

# The scripts whose code points are grouped by block, as they serve many scripts.
SHARED = {"Zyyy", "Zinh"}


def mapped(spec: str) -> set[int]:
    """The code points that the face `spec` maps in its best character map."""
    return set(open_face(spec, lazy=True).getBestCmap() or {})


def missing(office: set[int], bases: Iterable[set[int]]) -> set[int]:
    return office.difference(*bases)


def group(code: int) -> str:
    script = unicodedata.script(chr(code))
    name = unicodedata.script_name(script)
    return f"{name}: {unicodedata.block(chr(code))}" if script in SHARED else name


def by_group(codes: set[int]) -> list[tuple[str, int, int, int]]:
    """(group, count, first, last) for each group of `codes`, the largest first."""
    groups: dict[str, list[int]] = {}
    for code in sorted(codes):
        groups.setdefault(group(code), []).append(code)
    rows = [(name, len(found), found[0], found[-1]) for name, found in groups.items()]
    return sorted(rows, key=lambda row: (-row[1], row[0]))


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("office")
    parser.add_argument("bases", nargs="+")
    arguments = parser.parse_args(argv)
    office = mapped(arguments.office)
    gap = missing(office, (mapped(path) for path in arguments.bases))
    print(f"{len(gap)} of {len(office)} code points missing")
    for name, count, first, last in by_group(gap):
        print(f"{count}\t{name}\tU+{first:04X}..U+{last:04X}")


if __name__ == "__main__":
    main()
