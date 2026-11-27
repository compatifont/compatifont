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

`uv run -q --with fonttools --with freetype-py python3 -I -B own_vdmx.py OUT [--office OFFICE] FACE...`
`uv run -q --with fonttools --with freetype-py python3 -I -B own_vdmx.py OUT --office OFFICE --office-heights FACE...`
`uv run -q --with fonttools --with freetype-py python3 -I -B own_vdmx.py OUT --office OFFICE --without FAMILY [--tables VDMX,LTSH]`
"""
import argparse
import os
import struct
import sys

import freetype
from fontTools.ttLib import TTCollection, TTFont
from fontTools.ttLib.tables.DefaultTable import DefaultTable

SIZES = range(1, 256)
ANSI = [bytes([code]).decode("cp1252") for code in range(0x20, 0x100) if code not in (0x81, 0x8D, 0x8F, 0x90, 0x9D)]


def ansi_glyphs(path):
    """The glyph indices of the Windows ANSI characters that the face at `path` maps."""
    face = TTFont(path, lazy=True)
    cmap = face.getBestCmap()
    order = face.getGlyphOrder()
    index = {name: number for number, name in enumerate(order)}
    return sorted({index[cmap[ord(character)]] for character in ANSI if ord(character) in cmap})


def own_heights(path):
    """{pixels per em: (yMax, yMin)} of the face's own hinted Windows ANSI glyphs."""
    face = freetype.Face(path)
    glyphs = ansi_glyphs(path)
    heights = {}
    for size in SIZES:
        face.set_pixel_sizes(0, size)
        top, bottom = 0, 0
        for glyph in glyphs:
            face.load_glyph(glyph, freetype.FT_LOAD_DEFAULT | freetype.FT_LOAD_NO_BITMAP)
            outline = face.glyph.outline
            if outline.n_points == 0:
                continue
            box = outline.get_bbox()
            top = max(top, -((-box.yMax) // 64))
            bottom = min(bottom, box.yMin // 64)
        heights[size] = (top, bottom)
    return heights


def table_bytes(heights):
    """A `VDMX` table, version 1, of one ratio record of zeros for Windows ANSI and one group."""
    sizes = sorted(heights)
    header = struct.pack(">HHH", 1, 1, 1) + struct.pack(">BBBB", 1, 0, 0, 0)
    offset = len(header) + 2
    group = struct.pack(">HBB", len(sizes), sizes[0], sizes[-1])
    group += b"".join(struct.pack(">Hhh", size, *heights[size]) for size in sizes)
    return header + struct.pack(">H", offset) + group


def ansi_group(table):
    """{pixels per em: (yMax, yMin)} of the first group of a `VDMX` table for Windows ANSI
    whose ratio record takes in square pixels, as a Windows-like layout engine reads it, or {}."""
    ratios = struct.unpack_from(">H", table, 4)[0]
    for index in range(ratios):
        char_set, x, first, last = table[6 + 4 * index:10 + 4 * index]
        if char_set == 1 and ((x, first, last) == (0, 0, 0) or first <= x <= last):
            group = struct.unpack_from(">H", table, 6 + 4 * ratios + 2 * index)[0]
            count = struct.unpack_from(">H", table, group)[0]
            records = (struct.unpack_from(">Hhh", table, group + 4 + 6 * record) for record in range(count))
            return {size: (top, bottom) for size, top, bottom in records}
    return {}


def names(face):
    return tuple(str(face["name"].getDebugName(number) or "").strip().lower() for number in (1, 2))


def office_faces(folder):
    """{(family, style): face} of the font files in `folder` that have a `VDMX` table."""
    faces = {}
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        try:
            found = TTCollection(path, lazy=True).fonts if name.lower().endswith((".ttc", ".otc")) else [TTFont(path, lazy=True)]
        except Exception:
            continue
        for face in found:
            if "name" in face and "VDMX" in face:
                face.path = path
                faces.setdefault(names(face), face)
    return faces


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out")
    parser.add_argument("--office")
    parser.add_argument("--without")
    parser.add_argument("--tables", default="VDMX")
    parser.add_argument("--office-heights", action="store_true")
    parser.add_argument("faces", nargs="*")
    arguments = parser.parse_args()
    os.makedirs(arguments.out, exist_ok=True)
    office = office_faces(arguments.office) if arguments.office else {}
    if arguments.without:
        for (family, style), face in sorted(office.items()):
            if family == arguments.without.lower() and not face.path.lower().endswith((".ttc", ".otc")):
                copy = TTFont(face.path)
                tables = arguments.tables.split(",")
                for tag in tables:
                    del copy[tag]
                suffix = "-".join(tag.lower() for tag in tables)
                copy.save(os.path.join(arguments.out, f"{family.replace(' ', '-')}-{style.replace(' ', '-')}-without-{suffix}.ttf"))
                print(f"{family} {style}: written without {', '.join(tables)}", flush=True)
        return
    for path in arguments.faces:
        face = TTFont(path)
        if arguments.office_heights:
            theirs = office.get(names(face))
            if theirs is None:
                sys.exit(f"{os.path.basename(path)}: no Office face of its family and style")
            heights = ansi_group(theirs.getTableData("VDMX"))
        else:
            heights = own_heights(path)
        table = DefaultTable("VDMX")
        table.data = table_bytes(heights)
        face["VDMX"] = table
        face.save(os.path.join(arguments.out, os.path.basename(path)))
        line = f"{os.path.basename(path)}: {len(heights)} sizes"
        if arguments.office:
            theirs = office.get(names(face))
            if theirs is None:
                line += "; no Office face of its family and style"
            else:
                group = ansi_group(theirs.getTableData("VDMX"))
                same = sum(heights.get(size) == value for size, value in group.items())
                tops = sum(heights.get(size, (None,))[0] == value[0] for size, value in group.items())
                bottoms = sum(heights.get(size, (None, None))[1] == value[1] for size, value in group.items())
                line += f"; of the Office group's {len(group)} sizes, both heights equal at {same}, the top at {tops}, the bottom at {bottoms}"
        print(line, flush=True)


if __name__ == "__main__":
    main()
