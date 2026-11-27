"""table_compare.py OLD NEW [--except TAG]...: whether two faces have the same tables byte for
byte, read without a font library. `head` is compared without its checksum adjustment, which
every change of another table moves; each TAG of --except is left out, such as `name` when a
build changes only the names. Prints each table that differs or that one face lacks, and exits 1
when any does.

`python3 -I -B tools/table_compare.py OLD NEW [--except name]`
"""

import argparse
import sys
from collections.abc import Sequence

from fonts import number, read

# Where `head` holds its checksum adjustment, and its size.
CHECKSUM_ADJUSTMENT = (8, 4)


def tables(data: bytes) -> dict[str, bytes]:
    """Every table of the face `data` by its tag."""
    found = {}
    for at in range(12, 12 + 16 * number(data, 4), 16):
        offset, length = number(data, at + 8, 4), number(data, at + 12, 4)
        found[data[at : at + 4].decode("latin-1")] = data[offset : offset + length]
    if "head" in found:
        start, size = CHECKSUM_ADJUSTMENT
        head = found["head"]
        found["head"] = head[:start] + bytes(size) + head[start + size :]
    return found


def differing(old: bytes, new: bytes, left_out: Sequence[str]) -> list[str]:
    """The tags whose tables differ between the faces `old` and `new`, or that one lacks."""
    theirs, ours = tables(old), tables(new)
    tags = sorted((set(theirs) | set(ours)) - set(left_out))
    return [tag for tag in tags if theirs.get(tag) != ours.get(tag)]


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("old")
    parser.add_argument("new")
    parser.add_argument("--except", dest="left_out", action="append", default=[])
    arguments = parser.parse_args(argv)
    found = differing(read(arguments.old), read(arguments.new), arguments.left_out)
    count = len(tables(read(arguments.new)))
    if found:
        sys.exit(f"{arguments.new}: {len(found)} tables differ: {', '.join(found)}")
    print(f"{arguments.new}: equal, {count} tables")


if __name__ == "__main__":
    main()
