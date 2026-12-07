"""Gives each open-font draft a `VDMX` table of its own, made from its own glyphs.

For each FACE, at each size from 1 to 255 pixels per em, FreeType draws the glyphs of the
Windows ANSI characters (code page 1252) that the face maps, with the face's own hinting, and
the table holds the highest pixel row above the baseline and the lowest below it of all of them,
in one group for the Windows ANSI character set (`bCharSet` 1) with a ratio record of zeros,
which matches every device. No value comes from another font. Writes the face with the table to
OUT under its own file name.

With OFFICE, a folder of font files, it also finds the face of the same family and style there
(name IDs 1 and 2) and prints, per face, at how many of the sizes that the Office face's group
for Windows ANSI lists the two tables give the same heights, by count only.

With --without FAMILY instead of faces, it writes each face of FAMILY in OFFICE to OUT with its
`VDMX` table, or the tables that --tables lists (such as `LTSH`), removed and nothing else
changed, the test of whether a draft's moves come from a missing table; such copies of Office
faces stay in the scratch folder.

With --office-heights, each FACE takes instead the heights of the Office face's group for Windows
ANSI as metrics, as the drafts take its advances and `OS/2` values (the plan's hand-over list):
read from OFFICE when it runs, written into the draft in the scratch folder only, never committed.

`office_faces` finds the Office faces of a folder for the other steps of the build, with or
without a `VDMX` table.

`uv run -q --with fonttools --with freetype-py python3 -I -B own_vdmx.py OUT [--office OFFICE]
FACE...`
`uv run -q --with fonttools --with freetype-py python3 -I -B own_vdmx.py OUT --office OFFICE
--office-heights FACE...`
`uv run -q --with fonttools --with freetype-py python3 -I -B own_vdmx.py OUT --office OFFICE
--without FAMILY [--tables VDMX,LTSH]`
"""

import argparse
import os
import struct
import sys
from collections.abc import Sequence
from typing import Any

import freetype
from fontTools.ttLib import TTCollection, TTFont
from fontTools.ttLib.tables.DefaultTable import DefaultTable

SIZES = range(1, 256)
ANSI = [
    bytes([code]).decode("cp1252")
    for code in range(0x20, 0x100)
    if code not in (0x81, 0x8D, 0x8F, 0x90, 0x9D)
]
COLLECTIONS = (".ttc", ".otc")
# freetype-py defines its constants when it loads, which a type checker cannot see.
FREETYPE: Any = freetype
LOAD = FREETYPE.FT_LOAD_DEFAULT | FREETYPE.FT_LOAD_NO_BITMAP
# The heights of a face's glyphs at each size in pixels per em: the top and the bottom row.
Heights = dict[int, tuple[int, int]]


def ansi_glyphs(path: str) -> list[int]:
    """The glyph indices of the Windows ANSI characters that the face at `path` maps."""
    face = TTFont(path, lazy=True)
    cmap = face.getBestCmap() or {}
    index = {name: number for number, name in enumerate(face.getGlyphOrder())}
    return sorted({index[cmap[ord(character)]] for character in ANSI if ord(character) in cmap})


def own_heights(path: str) -> Heights:
    """{pixels per em: (yMax, yMin)} of the face's own hinted Windows ANSI glyphs."""
    face: Any = freetype.Face(path)
    glyphs = ansi_glyphs(path)
    heights = {}
    for size in SIZES:
        face.set_pixel_sizes(0, size)
        top, bottom = 0, 0
        for glyph in glyphs:
            face.load_glyph(glyph, LOAD)
            outline = face.glyph.outline
            if outline.n_points == 0:
                continue
            box = outline.get_bbox()
            top = max(top, -((-box.yMax) // 64))
            bottom = min(bottom, box.yMin // 64)
        heights[size] = (top, bottom)
    return heights


def table_bytes(heights: Heights) -> bytes:
    """A `VDMX` table, version 1, of one ratio record of zeros for Windows ANSI and one group."""
    sizes = sorted(heights)
    header = struct.pack(">HHH", 1, 1, 1) + struct.pack(">BBBB", 1, 0, 0, 0)
    offset = len(header) + 2
    group = struct.pack(">HBB", len(sizes), sizes[0], sizes[-1])
    group += b"".join(struct.pack(">Hhh", size, *heights[size]) for size in sizes)
    return header + struct.pack(">H", offset) + group


def ratio_group(table: bytes, wanted: int) -> Heights:
    """{pixels per em: (yMax, yMin)} of the first group of a `VDMX` table with `bCharSet == wanted`
    whose ratio record takes in square pixels, or {}."""
    ratios = struct.unpack_from(">H", table, 4)[0]
    for index in range(ratios):
        char_set, x, first, last = table[6 + 4 * index : 10 + 4 * index]
        if char_set == wanted and ((x, first, last) == (0, 0, 0) or first <= x <= last):
            group = struct.unpack_from(">H", table, 6 + 4 * ratios + 2 * index)[0]
            count = struct.unpack_from(">H", table, group)[0]
            records = (
                struct.unpack_from(">Hhh", table, group + 4 + 6 * record) for record in range(count)
            )
            return {size: (top, bottom) for size, top, bottom in records}
    return {}


def ansi_group(table: bytes) -> Heights:
    """{pixels per em: (yMax, yMin)} of the first group of a `VDMX` table for Windows ANSI
    whose ratio record takes in square pixels, as a Windows-like layout engine reads it, or {}."""
    return ratio_group(table, 1)


def names(face: TTFont) -> tuple[str, str]:
    """The face's family and style (name IDs 1 and 2) in lower case."""
    table: Any = face["name"]
    family, style = (str(table.getDebugName(number) or "").strip().lower() for number in (1, 2))
    return family, style


def faces_in(path: str) -> list[TTFont]:
    """The faces of the font file at `path`, none when it is not one."""
    try:
        if path.lower().endswith(COLLECTIONS):
            return list(TTCollection(path, lazy=True).fonts)
        return [TTFont(path, lazy=True)]
    except Exception:
        return []


def office_faces(folder: str) -> dict[tuple[str, str], Any]:
    """{(family, style): face} of the font files in `folder`, the first file in name order for
    each, with the face's file as `path`."""
    faces: dict[tuple[str, str], Any] = {}
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        found: list[Any] = faces_in(path)
        for face in found:
            if "name" in face:
                face.path = path
                faces.setdefault(names(face), face)
    return faces


def without(office: dict[tuple[str, str], Any], family: str, tables: list[str], out: str) -> None:
    """Writes each face of `family` in `office` without `tables`."""
    for (face_family, style), face in sorted(office.items()):
        if face_family != family.lower() or face.path.lower().endswith(COLLECTIONS):
            continue
        copy = TTFont(face.path)
        for tag in tables:
            del copy[tag]
        suffix = "-".join(tag.lower() for tag in tables)
        stem = f"{face_family.replace(' ', '-')}-{style.replace(' ', '-')}"
        copy.save(os.path.join(out, f"{stem}-without-{suffix}.ttf"))
        print(f"{face_family} {style}: written without {', '.join(tables)}", flush=True)


def compared(heights: Heights, theirs: Any) -> str:  # noqa: ANN401 - a fontTools face
    """How far `heights` agree with the Office face `theirs`, by counts."""
    if theirs is None:
        return "; no Office face of its family and style"
    if "VDMX" not in theirs:
        return "; no VDMX in the Office face"
    group = ansi_group(theirs.getTableData("VDMX"))
    same = sum(heights.get(size) == value for size, value in group.items())
    tops = sum(heights.get(size, (None, None))[0] == value[0] for size, value in group.items())
    bottoms = sum(heights.get(size, (None, None))[1] == value[1] for size, value in group.items())
    return (
        f"; of the Office group's {len(group)} sizes, both heights equal at {same}, "
        f"the top at {tops}, the bottom at {bottoms}"
    )


def with_vdmx(
    path: str, out: str, office: dict[tuple[str, str], Any] | None, office_heights: bool
) -> str:
    """Writes the face at `path` with its `VDMX` table into `out`; returns its line."""
    face = TTFont(path)
    theirs = (office or {}).get(names(face))
    if office_heights:
        if theirs is None or "VDMX" not in theirs:
            sys.exit(f"{os.path.basename(path)}: no Office face with VDMX of its family and style")
        data = theirs.getTableData("VDMX")
        heights = ansi_group(data) or ratio_group(data, 0)
    else:
        heights = own_heights(path)
    table: Any = DefaultTable("VDMX")
    table.data = table_bytes(heights)
    face["VDMX"] = table
    face.save(os.path.join(out, os.path.basename(path)))
    line = f"{os.path.basename(path)}: {len(heights)} sizes"
    return line + compared(heights, theirs) if office is not None else line


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="own_vdmx.py")
    parser.add_argument("out")
    parser.add_argument("--office")
    parser.add_argument("--without")
    parser.add_argument("--tables", default="VDMX")
    parser.add_argument("--office-heights", action="store_true")
    parser.add_argument("faces", nargs="*")
    arguments = parser.parse_args(argv)
    os.makedirs(arguments.out, exist_ok=True)
    office = office_faces(arguments.office) if arguments.office else None
    if arguments.without:
        without(office or {}, arguments.without, arguments.tables.split(","), arguments.out)
        return
    for path in arguments.faces:
        print(with_vdmx(path, arguments.out, office, arguments.office_heights), flush=True)


if __name__ == "__main__":
    main()
