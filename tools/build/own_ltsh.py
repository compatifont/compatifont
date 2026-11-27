"""own_ltsh.py measure XTASK DATA SOURCE FACE | OUT DATA FACE...: gives each open-font draft an
`LTSH` table of its own, from the hinter of the layout engine XTASK on the draft, kept as data so
that a build needs no layout engine.

A Windows-like layout engine takes a glyph's advance as linear when the face has a font or control program, its
`head` flags say that the instructions may alter advances (bit 4), and its `LTSH` table gives the
glyph a threshold at or below the size; a face whose instructions sit in its glyphs only, as the
drafts' deltas do, has its advances hinted at every size. For each FACE this makes a copy whose
every advance is linear (a control program that does nothing and bit 4 clear), compares the two
with `XTASK face-match --all` at 1 to 255 pixels per em in device widths and bi-level advances
(`measure`, which writes DATA: a header with the SHA-256 of FACE and SOURCE, the commit of the
layout engine, then for each character the largest size where its hinted advance differs,
`U+XXXX<TAB>size`), and gives each glyph the threshold one above the largest size where its hinted advance differs
from the linear one (1 where none does, 255 at most), so that the draft keeps every hinted
advance below the threshold and takes the linear one from it on. A glyph that no character maps
takes 255. Without `measure`, writes each face with the control program, bit 4 set and the table
from DATA (a file, or a folder with STYLE.ltsh.tsv for each style) to OUT under its own file
name, refusing a face that DATA was not measured on, and prints per face the count of glyphs by
threshold band, by count only. No value comes from another font.

`uv run -q --with fonttools python3 -I -B tools/build/own_ltsh.py measure XTASK DATA SOURCE FACE`
`uv run -q --with fonttools python3 -I -B tools/build/own_ltsh.py OUT DATA FACE...`
"""
import os
import re
import subprocess
import sys
import tempfile

from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import ttProgram

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import advance_deltas  # noqa: E402

ALTERS_ADVANCE = 1 << 4
LARGEST = 255
PLACE = re.compile(r"^\tU\+([0-9A-F]+) at (\d+) px\t")


def with_control_program(face):
    """`face` with a control program that does nothing, so that the engine reads its flags."""
    if "prep" not in face and "fpgm" not in face:
        program = newTable("prep")
        program.program = ttProgram.Program()
        program.program.fromAssembly(["PUSHB[ ]", "0", "POP[ ]"])
        face["prep"] = program
    return face


def hinted_sizes(xtask, path, linear):
    """{code point: largest size from 1 to 255 where the face's hinted advance differs from its
    linear one}."""
    result = subprocess.run(
        [xtask, "face-match", path, linear, "--all", "--kind", "device-width,bi-level", "--sizes", f"1-{LARGEST}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode not in (0, 1):
        sys.exit(f"face-match failed on {path}: {result.stderr.strip()}")
    largest = {}
    for line in result.stdout.splitlines():
        found = PLACE.match(line)
        if found:
            code, size = int(found.group(1), 16), int(found.group(2))
            largest[code] = max(largest.get(code, 0), size)
    return largest


def measure(xtask, data, source, path):
    with tempfile.TemporaryDirectory() as scratch:
        linear = os.path.join(scratch, "linear.ttf")
        copy = with_control_program(TTFont(path))
        copy["head"].flags &= ~ALTERS_ADVANCE
        copy.save(linear)
        largest = hinted_sizes(xtask, path, linear)
    advance_deltas.write(data, advance_deltas.sha256(path), source, "U+XXXX\tsize",
                         [f"U+{code:04X}\t{size}" for code, size in sorted(largest.items())])
    print(f"{os.path.basename(path)}: {len(largest)} characters with a hinted advance", flush=True)


def main():
    if len(sys.argv) == 6 and sys.argv[1] == "measure":
        measure(*sys.argv[2:6])
        return
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    out, data, faces = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(out, exist_ok=True)
    for path in faces:
        rows = advance_deltas.read(advance_deltas.data_of(data, path, "ltsh"), path)
        largest = {int(code[2:], 16): int(size) for code, size in rows}
        face = with_control_program(TTFont(path))
        face["head"].flags |= ALTERS_ADVANCE
        order = face.getGlyphOrder()
        mapped = {}
        for code, name in face.getBestCmap().items():
            mapped[name] = max(mapped.get(name, 0), largest.get(code, 0))
        thresholds = {name: LARGEST for name in order}
        for name, size in mapped.items():
            thresholds[name] = min(LARGEST, size + 1)
        table = newTable("LTSH")
        table.yPels = thresholds
        face["LTSH"] = table
        face.save(os.path.join(out, os.path.basename(path)))
        bands = {"1": 0, "2-50": 0, "51-254": 0, "255": 0}
        for value in thresholds.values():
            bands["1" if value == 1 else "2-50" if value <= 50 else "255" if value == LARGEST else "51-254"] += 1
        print(f"{os.path.basename(path)}: {len(order)} glyphs, thresholds {bands}", flush=True)


if __name__ == "__main__":
    main()
