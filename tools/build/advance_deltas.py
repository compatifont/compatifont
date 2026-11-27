"""advance_deltas.py measure XTASK OFFICE DATA SOURCE FACE | apply OUT DATA FACE...: the deltas
that give an open font's draft the device widths of its Office face, kept as data so that a build
needs no layout engine.

`measure` runs `XTASK advance-deltas FACE OFFICE_FACE` (the command of an outside layout engine,
which writes the face with a delta on the advance point of each glyph at each size where its
device width in the engine's TrueType interpreter differs from the Office face's), with OFFICE_FACE the face of the same family and
style in OFFICE, reads back from each glyph's program the instructions that it appended, and
writes DATA: a header with the SHA-256 of FACE and SOURCE (the commit of the layout engine that
measured them), then one line per delta, `U+XXXX<TAB>size<TAB>pixels`, by character, as the
command orders them. The data holds the differences only, never a width of the Office face.

`apply` gives each FACE the deltas of DATA (DATA may name a folder, whose file STYLE.deltas.tsv
belongs to the face of that style): after each glyph's own program, `PUSHB[0] 1, SZP2`,
`SVTCA[1]`, then for each delta `MPPEM, PUSHW[0] size, EQ, IF, PUSHW[0] point, PUSHW[0] pixels ×
64, SHPIX, EIF`, with point the glyph's advance point (the second point after its outline's), and
`maxp` raised to the longest program and a stack of two. It refuses a face whose SHA-256 is not
the one that DATA was measured on, so that stale data never enters a build. Writes each face to
OUT under its own file name.

`uv run -q --with fonttools python3 -I -B tools/build/advance_deltas.py measure|apply ...`
"""
import hashlib
import os
import struct
import subprocess
import sys
import tempfile

from fontTools.ttLib import TTFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import own_vdmx  # noqa: E402

PREFIX = bytes([0xB0, 1, 0x15, 0x01])
DELTA = 14
STACK = 2


def sha256(path):
    with open(path, "rb") as file:
        return hashlib.sha256(file.read()).hexdigest()


def program(glyph):
    """The instructions of a simple glyph's raw data, or None for an empty or composite glyph."""
    data = glyph.data if hasattr(glyph, "data") else None
    if not data or struct.unpack(">h", data[:2])[0] < 0:
        return None
    contours = struct.unpack(">h", data[:2])[0]
    at = 10 + 2 * contours
    length = struct.unpack(">H", data[at:at + 2])[0]
    return data[at + 2:at + 2 + length]


def appended(before, after):
    """[(size, pixels)] of the delta program that `after` adds to `before`."""
    if after is None or before is None or after == before or not after.startswith(before):
        return []
    added = after[len(before):]
    if not added.startswith(PREFIX) or (len(added) - len(PREFIX)) % DELTA:
        raise SystemExit("an appended program is not one of advance deltas")
    found = []
    for at in range(len(PREFIX), len(added), DELTA):
        part = added[at:at + DELTA]
        size = struct.unpack(">H", part[2:4])[0]
        pixels = struct.unpack(">h", part[10:12])[0] // 64
        found.append((size, pixels))
    return found


def measure(xtask, office_dir, data, source, path):
    face = TTFont(path)
    office = own_vdmx.office_faces(office_dir)[own_vdmx.names(face)]
    with tempfile.TemporaryDirectory() as scratch:
        out = os.path.join(scratch, "deltas.ttf")
        done = subprocess.run([xtask, "advance-deltas", path, office.path, out], capture_output=True, text=True,
                              check=False)
        if done.returncode != 0:
            raise SystemExit(f"advance-deltas failed on {path}: {done.stderr.strip()}")
        changed = TTFont(out)
    glyphs, moved = face["glyf"], changed["glyf"]
    lines, seen = [], set()
    for code, name in sorted(face.getBestCmap().items()):
        if name in seen:
            continue
        seen.add(name)
        for size, pixels in appended(program(glyphs.glyphs[name]), program(moved.glyphs[name])):
            lines.append(f"U+{code:04X}\t{size}\t{pixels}")
    write(data, sha256(path), source, "U+XXXX\tsize\tpixels", lines)
    print(f"{os.path.basename(path)}: {len(lines)} deltas", flush=True)


def write(data, face, source, columns, lines):
    os.makedirs(os.path.dirname(os.path.abspath(data)), exist_ok=True)
    with open(data, "w") as file:
        file.write(f"# face {face}\n# source {source}\n# {columns}\n")
        file.writelines(line + "\n" for line in lines)


def read(data, path):
    """The rows of DATA, after the check that it was measured on the face at `path`."""
    with open(data) as file:
        text = file.read().splitlines()
    measured = next(line.split()[2] for line in text if line.startswith("# face "))
    if measured != sha256(path):
        raise SystemExit(f"{data} was measured on another face than {path}: measure it again")
    return [line.split("\t") for line in text if line and not line.startswith("#")]


def data_of(data, path, kind):
    """DATA itself, or in a folder DATA the file of the face's style."""
    if os.path.isdir(data):
        stem = os.path.basename(path).removesuffix(".ttf")
        style = next(style for style in ("BoldItalic", "Bold", "Italic", "Regular") if stem.endswith("-" + style))
        return os.path.join(data, f"{style}.{kind}.tsv")
    return data


def apply(out, data, path):
    face = TTFont(path)
    cmap = face.getBestCmap()
    by_glyph = {}
    for code, size, pixels in read(data_of(data, path, "deltas"), path):
        by_glyph.setdefault(cmap[int(code[2:], 16)], []).append((int(size), int(pixels)))
    glyf, longest = face["glyf"], 0
    for name, deltas in by_glyph.items():
        glyph = glyf.glyphs[name]
        raw = glyph.data
        contours = struct.unpack(">h", raw[:2])[0]
        at = 10 + 2 * contours
        points = struct.unpack(">H", raw[at - 2:at])[0] + 1
        length = struct.unpack(">H", raw[at:at + 2])[0]
        own = raw[at + 2:at + 2 + length]
        point = points + 1
        added = bytearray(PREFIX)
        for size, pixels in deltas:
            added += bytes([0x4B, 0xB8]) + struct.pack(">H", size) + bytes([0x54, 0x58, 0xB8]) + struct.pack(">H", point)
            added += bytes([0xB8]) + struct.pack(">h", pixels * 64) + bytes([0x38, 0x59])
        instructions = own + bytes(added)
        glyph.data = raw[:at] + struct.pack(">H", len(instructions)) + instructions + raw[at + 2 + length:]
        longest = max(longest, len(instructions))
    limits = face["maxp"]
    limits.maxSizeOfInstructions = max(limits.maxSizeOfInstructions, longest)
    limits.maxStackElements = max(limits.maxStackElements, STACK)
    os.makedirs(out, exist_ok=True)
    face.save(os.path.join(out, os.path.basename(path)))
    print(f"{os.path.basename(path)}: deltas on {len(by_glyph)} glyphs", flush=True)


def main(argv):
    if len(argv) >= 7 and argv[1] == "measure":
        measure(*argv[2:7])
    elif len(argv) >= 5 and argv[1] == "apply":
        for path in argv[4:]:
            apply(argv[2], argv[3], path)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
