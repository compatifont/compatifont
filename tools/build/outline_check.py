"""The test of the open fonts' build that no outline is scaled or stretched: fails when a glyph of a
draft differs from its base's outline by more than a move across, outside a named list of glyphs
drawn new.

- Each glyph of DRAFT whose name BASE has (Arimo or Tinos, the same style, the same units per em)
  must have the base glyph's contours, components decomposed, each point moved by one and the same
  x and not at all in y; a glyph without contours passes (an empty glyph has no shape to keep).
- Each glyph that OUTLINES (FACE.outlines.tsv of `arabic_observed.py`) lists must be NOTO's glyphs
  at their x and y, less the lift, in the draft's units (one scale for both sides, the units per
  em of the draft over Noto's), moved by the listed x, followed by exactly the listed joining
  strokes as rectangles, all moved up by the face's one rise that the list's first line gives,
  the same for every listed glyph; no other glyph may move up or down, save one: each glyph that
  HAMZA (FACE.hamza.tsv of `hamza_move.py`: name, contour indices, amount) lists must have exactly
  the listed contours, its hamza, moved up by the listed amount, which is more than 0, and must be
  a glyph of OUTLINES; and each glyph that MARKS (FACE.marks.tsv of `vowel_marks.py`: name, amount)
  lists, an Arabic vowel mark, must have its whole outline moved up or down by the listed amount
  and must be a glyph of OUTLINES.
- Each other glyph whose name NOTO has (or has without a `.N` that the merge of Noto's Arabic
  added where the base had the name) must be Noto's glyph in the draft's units, moved by one x.
- Any other glyph with contours fails, unless DRAWN_NEW (a file of glyph names, one per line)
  names it.

Prints the counts and each failing glyph's name, and exits 1 when any glyph fails.

`uv run -q --with fonttools python3 -I -B outline_check.py DRAFT BASE [--noto NOTO --outlines OUTLINES [--hamza HAMZA] [--marks MARKS]] [--drawn-new DRAWN_NEW]`
"""
import argparse
import collections
import sys

from fontTools.pens.recordingPen import DecomposingRecordingPen, RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont


def contours(font, name, transform=(1, 0, 0, 1, 0, 0)):
    """The glyph `name` of `font`, components decomposed, as a list of contours of (x, y, on curve)."""
    glyph_set = font.getGlyphSet()
    recording = DecomposingRecordingPen(glyph_set)
    glyph_set[name].draw(recording)
    return of_recording(recording, transform)


def of_recording(recording, transform):
    pen = TTGlyphPen(None)
    recording.replay(TransformPen(pen, transform))
    return of_glyph(pen.glyph())


def of_glyph(glyph):
    if glyph.numberOfContours <= 0:
        return []
    found, start = [], 0
    for end in glyph.endPtsOfContours:
        found.append([(x, y, flag & 1) for (x, y), flag in zip(glyph.coordinates[start:end + 1], glyph.flags[start:end + 1])])
        start = end + 1
    return found


def drawn(font, name):
    glyf = font["glyf"]
    glyph = glyf[name]
    if glyph.isComposite():
        return contours(font, name)
    return of_glyph(glyph)


def moved_only(ours, theirs):
    """Whether `ours` is `theirs` moved by one x and no y."""
    if len(ours) != len(theirs) or any(len(a) != len(b) for a, b in zip(ours, theirs)):
        return False
    moves = {(a[0] - b[0], a[1] - b[1], a[2] - b[2]) for c, d in zip(ours, theirs) for a, b in zip(c, d)}
    return len(moves) <= 1 and all(dy == 0 and flag == 0 for _, dy, flag in moves)


def rectangle(x0, x1, y0, y1):
    return [(x0, y0, 1), (x0, y1, 1), (x1, y1, 1), (x1, y0, 1)]


def noto_expected(noto, entry, scale, rise=0):
    """The contours that an entry of the outlines list gives: Noto's glyphs, the move and strokes,
    all moved up by `rise`."""
    glyph_text, lift, move, strokes = entry
    order, glyph_set = noto.getGlyphOrder(), noto.getGlyphSet()
    recording = RecordingPen()
    for part in glyph_text.split(";"):
        glyph, x, y = (int(v) for v in part.split(":"))
        if glyph == 0:
            continue
        pen = DecomposingRecordingPen(glyph_set)
        glyph_set[order[glyph]].draw(pen)
        pen.replay(TransformPen(recording, (1, 0, 0, 1, x, y)))
    found = of_recording(recording, (scale, 0, 0, scale, int(move), -float(lift) * scale))
    for stroke in [] if strokes == "-" else strokes.split(";"):
        found.append(rectangle(*(int(v) for v in stroke.split(":"))))
    return [[(x, y + rise, flag) for x, y, flag in contour] for contour in found]


def hamza_moved(contours, indices, amount):
    """`contours` with the contours `indices` moved up by `amount`."""
    return [[(x, y + amount, flag) for x, y, flag in contour] if index in indices else contour for index, contour in enumerate(contours)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("draft")
    parser.add_argument("base")
    parser.add_argument("--noto")
    parser.add_argument("--outlines")
    parser.add_argument("--hamza")
    parser.add_argument("--marks")
    parser.add_argument("--drawn-new")
    arguments = parser.parse_args()
    draft, base = TTFont(arguments.draft), TTFont(arguments.base)
    if draft["head"].unitsPerEm != base["head"].unitsPerEm:
        raise SystemExit("the draft and its base have other units per em")
    listed, rise = {}, 0
    if arguments.outlines:
        for line in open(arguments.outlines):
            name, *entry = line.rstrip("\n").split("\t")
            if name == "#rise":
                rise = int(entry[0])
            else:
                listed[name] = entry
    hamza = {}
    for line in open(arguments.hamza) if arguments.hamza else []:
        name, indices, amount, *_ = line.rstrip("\n").split("\t")
        hamza[name] = ({int(index) for index in indices.split(",")}, int(amount))
    marks = {}
    for line in open(arguments.marks) if arguments.marks else []:
        name, amount, *_ = line.rstrip("\n").split("\t")
        marks[name] = int(amount)
    new = {line.strip() for line in open(arguments.drawn_new)} if arguments.drawn_new else set()
    noto = TTFont(arguments.noto) if arguments.noto else None
    scale = draft["head"].unitsPerEm / noto["head"].unitsPerEm if noto else 1
    base_names = set(base.getGlyphOrder())
    noto_names = set(noto.getGlyphOrder()) if noto else set()

    def noto_name(name):
        """Noto's name of a glyph that the merge of Noto's Arabic into the draft renamed: `.N` added
        where the base had the name already."""
        stem, _, number = name.rpartition(".")
        return stem if number.isdigit() and stem in noto_names and stem in base_names else name

    counts, failing = collections.Counter(), []
    for name in draft.getGlyphOrder():
        ours = drawn(draft, name)
        if name in listed and name in hamza:
            kind = "from Noto, hamza moved up"
            indices, amount = hamza[name]
            ok = noto is not None and amount > 0 and ours == hamza_moved(noto_expected(noto, listed[name], scale, rise), indices, amount)
        elif name in listed and name in marks:
            kind = "from Noto, vowel mark moved"
            expected = noto_expected(noto, listed[name], scale, rise) if noto is not None else None
            ok = expected is not None and marks[name] != 0 and ours == hamza_moved(expected, set(range(len(expected))), marks[name])
        elif name in hamza or name in marks:
            kind, ok = "moved outside OUTLINES, or both a hamza and a vowel mark", False
        elif name in listed:
            kind = "from Noto"
            ok = noto is not None and ours == noto_expected(noto, listed[name], scale, rise)
        elif not ours:
            kind, ok = "empty", True
        elif name in base_names:
            kind = "from the base"
            ok = moved_only(ours, contours(base, name))
        elif noto is not None and noto_name(name) in noto_names:
            kind = "Noto's by name"
            ok = moved_only(ours, contours(noto, noto_name(name), (scale, 0, 0, scale, 0, 0)))
        else:
            kind, ok = "drawn new", name in new
        counts[(kind, ok)] += 1
        if not ok:
            failing.append(name)
    print({f"{kind} {'passes' if ok else 'fails'}": count for (kind, ok), count in sorted(counts.items())}, f"Arabic rise {rise}")
    for name in failing:
        print(f"fails: {name}")
    sys.exit(1 if failing else 0)


if __name__ == "__main__":
    main()
