"""own_hdmx.py measure XTASK DATA SOURCE OFFICE FACE [--office-widths] | OUT DATA OFFICE
[--office-widths] FACE...: gives each open-font draft an `hdmx` table of its own: the device
widths that F-Office's interpreter gives the draft's own glyphs (`XTASK device-widths`), at the
sizes that the Office face's `hdmx` lists, kept as data so that a build needs no layout engine.

`measure` writes DATA: a header with the SHA-256 of FACE and SOURCE, the commit of the layout
engine, then `glyph<TAB>size<TAB>width` by glyph number for each glyph whose width the table
keeps (with --office-widths, those that no character of the Office face maps). Without
`measure`, DATA (a file, or a folder with STYLE.hdmx.tsv for each style) gives the widths, and a
face that DATA was not measured on is refused.

For each FACE it finds the Office face of the same family and style in OFFICE (name IDs 1 and 2),
takes the list of sizes of its `hdmx`, writes the draft with an `hdmx` of its own widths at those
sizes to OUT under its own file name, and prints at how many places (character and size) the
draft's table and the Office face's give the same width, by count only. No width comes from the
Office face.

With --office-widths, each glyph that a character maps in both faces takes instead the Office
face's width for that character as a metric, as the drafts take its advances (the plan's hand-over
list, "hinted widths at every size"): F-Office's interpreter itself gives the Office faces' own
`hdmx` widths at only about 94 % of their places, so no table of F-Office's widths can equal
them. The widths are read from OFFICE when it runs and written into the draft in the scratch
folder only, never committed. A width above 255, which `hdmx` cannot hold, is written as 255.

`uv run -q --with fonttools --with freetype-py python3 -I -B tools/build/own_hdmx.py measure XTASK DATA SOURCE OFFICE FACE [--office-widths]`
`uv run -q --with fonttools --with freetype-py python3 -I -B tools/build/own_hdmx.py OUT DATA OFFICE [--office-widths] FACE...`
"""
import os
import subprocess
import sys

from fontTools.ttLib import TTFont, newTable

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import advance_deltas  # noqa: E402
import own_vdmx  # noqa: E402


def device_widths(xtask, path, sizes):
    """{(glyph id, size): width in dots} that F-Office's interpreter gives the face at `path`."""
    result = subprocess.run(
        [xtask, "device-widths", path, "--ppem", ",".join(map(str, sizes))],
        capture_output=True,
        text=True,
        check=True,
    )
    widths = {}
    for line in result.stdout.splitlines()[1:]:
        glyph, size, width, _ = line.split("\t")
        widths[(int(glyph), int(size))] = int(width)
    return widths


def by_character(face, table):
    """{(code point, size): width} of an `hdmx` table of `face`."""
    return {
        (code, size): widths[name]
        for size, widths in table.hdmx.items()
        for code, name in face.getBestCmap().items()
        if name in widths
    }


def replaced(face, theirs):
    """The glyphs of `face` that take the Office face's widths: those of the characters that both map."""
    office_cmap = theirs.getBestCmap()
    return {name for code, name in face.getBestCmap().items() if code in office_cmap}


def measure(arguments):
    office_widths = "--office-widths" in arguments
    xtask, data, source, office_dir, path = [argument for argument in arguments if argument != "--office-widths"]
    face = TTFont(path)
    theirs = own_vdmx.office_faces(office_dir).get(own_vdmx.names(face))
    if theirs is None or "hdmx" not in theirs:
        sys.exit(f"{os.path.basename(path)}: no Office face with hdmx of its family and style")
    sizes = sorted(theirs["hdmx"].hdmx)
    skip = replaced(face, theirs) if office_widths else set()
    order = face.getGlyphOrder()
    widths = device_widths(xtask, path, sizes)
    lines = [f"{glyph}\t{size}\t{width}" for (glyph, size), width in sorted(widths.items()) if order[glyph] not in skip]
    advance_deltas.write(data, advance_deltas.sha256(path), source, "glyph\tsize\twidth", lines)
    print(f"{os.path.basename(path)}: {len(lines)} widths of {len(sizes)} sizes", flush=True)


def main():
    if len(sys.argv) >= 7 and sys.argv[1] == "measure":
        measure(sys.argv[2:])
        return
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    out, data, office_dir, faces = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
    office_widths = "--office-widths" in faces
    faces = [face for face in faces if face != "--office-widths"]
    os.makedirs(out, exist_ok=True)
    office = own_vdmx.office_faces(office_dir)
    for path in faces:
        face = TTFont(path)
        theirs = office.get(own_vdmx.names(face))
        if theirs is None or "hdmx" not in theirs:
            print(f"{os.path.basename(path)}: no Office face with hdmx of its family and style", flush=True)
            continue
        sizes = sorted(theirs["hdmx"].hdmx)
        rows = advance_deltas.read(advance_deltas.data_of(data, path, "hdmx"), path)
        widths = {(int(glyph), int(size)): int(width) for glyph, size, width in rows}
        order = face.getGlyphOrder()
        table = newTable("hdmx")
        table.hdmx = {size: {name: min(255, widths.get((index, size), 0)) for index, name in enumerate(order)} for size in sizes}
        if office_widths:
            office_cmap = theirs.getBestCmap()
            for code, name in face.getBestCmap().items():
                if code in office_cmap:
                    for size in sizes:
                        table.hdmx[size][name] = theirs["hdmx"].hdmx[size][office_cmap[code]]
        face["hdmx"] = table
        face.save(os.path.join(out, os.path.basename(path)))
        ours, office_widths = by_character(face, table), by_character(theirs, theirs["hdmx"])
        shared = [key for key in office_widths if key in ours]
        same = sum(ours[key] == office_widths[key] for key in shared)
        print(f"{os.path.basename(path)}: {len(sizes)} sizes; of {len(shared)} places of characters that both map, the widths are equal at {same}", flush=True)


if __name__ == "__main__":
    main()
