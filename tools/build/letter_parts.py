"""letter_parts.py OUT FACE (--characters CODES | --again LIST): draws each listed character that
FACE maps to a glyph without ink from the font's own letters that its compatibility decomposition
names, such as U+FB00 from f and f, or the Roman numeral eight U+2167 from V, I, I and I.

FACE is a face of a draft whose glyphs have their base's outlines (`own_outlines.py`). The parts,
the characters of the character's one-level compatibility decomposition (`<compat>` in the
Unicode data), stand side by side, each at its own advance, with each joint closed or opened by
one amount, so that the parts fill the advance that the glyph has, the Office face's. The first
part keeps its place in its own advance, and each part keeps its outline, moved across only, so
the glyph looks like its letters typed in a row. A listed character without such a
decomposition, or with a part that FACE does not draw, keeps its empty glyph. CODES is a
comma-separated list of `U+XXXX` and inclusive `U+XXXX-U+YYYY` ranges.

With `--again LIST`, a list that an earlier run wrote, draws each glyph that it lists again in
the same way, over the glyph that it has, from the letters at their places in FACE: the build
moves each letter sideways after the first run (`ink_overlap.py`), and the glyph follows them.

Writes the face to OUT under its file name and FACE.composed.tsv beside it, one line per glyph:
the glyph's name, its character, then each part as GLYPH@X, the part's glyph and the left edge
of its points in the new glyph, which `outline_check.py --composed` checks. Prints the count.

`uv run -q --with fonttools python3 -I -B letter_parts.py OUT FACE --characters
U+FB00,U+2160-U+217F`
"""

import argparse
import os
import sys
import unicodedata
from collections.abc import Sequence
from typing import Any

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from borrowed_glyphs import has_outline, parse_codes


def parts_of(code: int) -> list[int]:
    """The characters of the one-level compatibility decomposition of `code`, none without one."""
    fields = unicodedata.decomposition(chr(code)).split()
    if not fields or fields[0] != "<compat>":
        return []
    return [int(field, 16) for field in fields[1:]]


def places(advances: Sequence[int], advance: int) -> list[int]:
    """The origin of each part: side by side at their advances, each joint closed by one amount
    (opened when negative) so that the parts fill `advance`, each place rounded to a unit."""
    joints = len(advances) - 1
    closed = (sum(advances) - advance) / joints if joints else 0
    return [round(sum(advances[:index]) - index * closed) for index in range(len(advances))]


def drawn(face: TTFont, name: str, move: int) -> Any:  # noqa: ANN401 - a fontTools glyph
    """The glyph `name` of `face`, components decomposed, moved across by `move`."""
    glyph_set = face.getGlyphSet()
    recording = DecomposingRecordingPen(glyph_set)
    glyph_set[name].draw(recording)
    pen = TTGlyphPen(None)
    recording.replay(TransformPen(pen, (1, 0, 0, 1, move, 0)))
    glyph: Any = pen.glyph()
    glyph.recalcBounds(face["glyf"])
    return glyph


def composed(face: TTFont, code: int, again: bool = False) -> str | None:
    """Draws the glyph of `code` from its parts; returns its line of the list, or None when the
    face does not map it, draws it already (unless `again`), or lacks a part."""
    cmap = face.getBestCmap() or {}
    name, codes = cmap.get(code), parts_of(code)
    if name is None or (has_outline(face, name) and not again) or not codes:
        return None
    names = [cmap.get(part) for part in codes]
    if any(part is None or not has_outline(face, part) for part in names):
        return None
    hmtx: Any = face["hmtx"]
    found = [part for part in names if part is not None]
    origins = places([hmtx.metrics[part][0] for part in found], hmtx.metrics[name][0])
    pen = TTGlyphPen(None)
    cells = []
    glyph_set = face.getGlyphSet()
    for part, origin in zip(found, origins, strict=True):
        recording = DecomposingRecordingPen(glyph_set)
        glyph_set[part].draw(recording)
        recording.replay(TransformPen(pen, (1, 0, 0, 1, origin, 0)))
        cells.append(f"{part}@{drawn(face, part, origin).xMin}")
    glyph: Any = pen.glyph()
    glyph.recalcBounds(face["glyf"])
    face["glyf"][name] = glyph
    hmtx.metrics[name] = (hmtx.metrics[name][0], glyph.xMin)
    return "\t".join([name, f"{code:04X}", *cells])


def listed(path: str) -> set[int]:
    """The characters of the glyphs that the list at `path` names."""
    with open(path) as file:
        return {int(line.split("\t")[1], 16) for line in file if line.strip()}


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="letter_parts.py")
    parser.add_argument("out")
    parser.add_argument("face")
    chosen = parser.add_mutually_exclusive_group(required=True)
    chosen.add_argument("--characters")
    chosen.add_argument("--again")
    arguments = parser.parse_args(argv)
    face = TTFont(arguments.face)
    again = arguments.again is not None
    codes = listed(arguments.again) if again else parse_codes(arguments.characters)
    lines = [line for code in sorted(codes) if (line := composed(face, code, again)) is not None]
    os.makedirs(arguments.out, exist_ok=True)
    target = os.path.join(arguments.out, os.path.basename(arguments.face))
    face.save(target)
    with open(target + ".composed.tsv", "w") as file:
        file.write("".join(line + "\n" for line in lines))
    print(f"{os.path.basename(target)}: {len(lines)} glyphs from the font's own letters")


if __name__ == "__main__":
    main()
