"""Whether a draft's Arabic glyphs have the Office face's dimensions: shapes each Arabic character
that the Office face maps in its four joining contexts with both faces and, for each pair of an
Office glyph and the draft's glyph at the same place, compares the advance and the top, bottom and
height of the ink box. Prints counts only, never a value of the Office face: the pairs whose
advance, top, bottom and height are equal, and the others by how far they differ, in hundredths
of an em. `rise` gives the one vertical move of a draft's Arabic glyphs measured from the Office
face: the median, over those pairs, of how far the middle of the Office glyph's ink box sits above
the draft's, in the draft's units; with `--rise N` the counts are those of the draft's Arabic
glyphs moved up by N units.

`uv run -q --with uharfbuzz --with fonttools --with freetype-py python3 -I -B arabic_dimensions.py OFFICE DRAFT [--rise N]`
"""
import collections
import os
import sys

import uharfbuzz as hb
from fontTools.ttLib import TTFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arabic_ranges  # noqa: E402
from arabic_forms import FORMS  # noqa: E402

BANDS = (0, 1, 2, 5, 10)


def shaper(path):
    font = hb.Font(hb.Face(open(path, "rb").read()))

    def shape(text):
        buffer = hb.Buffer()
        buffer.add_codepoints(text)
        buffer.guess_segment_properties()
        buffer.cluster_level = hb.BufferClusterLevel.MONOTONE_CHARACTERS
        hb.shape(font, buffer, {})
        return [(i.codepoint, i.cluster, p.x_advance) for i, p in zip(buffer.glyph_infos, buffer.glyph_positions)]

    return shape


def ink(path):
    """{glyph id: (bottom, top) or None} of the face at `path`, and its units per em."""
    face = TTFont(path)
    glyf, order = face["glyf"], face.getGlyphOrder()
    boxes = {}
    for index, name in enumerate(order):
        glyph = glyf[name]
        glyph.recalcBounds(glyf)
        boxes[index] = (glyph.yMin, glyph.yMax) if glyph.numberOfContours != 0 else None
    return boxes, face["head"].unitsPerEm, face


def band(difference, units):
    hundredths = abs(difference) * 100 / units
    return next((f"<= {limit}" for limit in BANDS if hundredths <= limit), f"> {BANDS[-1]}")


def glyph_pairs(office_path, draft_path, office, draft, office_face):
    """{(Office glyph, draft glyph, Office advance, draft advance)} of each Arabic character that
    the Office face maps in its four joining contexts, and the count of contexts whose glyph
    counts differ."""
    codes = [code for code in office_face.getBestCmap() if arabic_ranges.arabic(code) and code != 0x0640]
    pairs, unequal_counts = set(), 0
    for code in codes:
        for before, after in FORMS.values():
            text = before + [code] + after
            theirs = [glyph for glyph in office(text) if glyph[1] == len(before)]
            ours = [glyph for glyph in draft(text) if glyph[1] == len(before)]
            if len(theirs) != len(ours):
                unequal_counts += 1
                continue
            pairs.update((a[0], b[0], a[2], b[2]) for a, b in zip(theirs, ours))
    return pairs, unequal_counts, len(codes)


def rise(office_path, draft_path):
    """The draft's Arabic rise in its units: the median of how far the middle of the Office
    glyph's ink box sits above the draft glyph's."""
    office_ink, office_units, office_face = ink(office_path)
    draft_ink, draft_units, _ = ink(draft_path)
    pairs, _, _ = glyph_pairs(office_path, draft_path, shaper(office_path), shaper(draft_path), office_face)
    scale = draft_units / office_units
    differences = sorted(
        (sum(office_ink[a]) * scale - sum(draft_ink[b])) / 2
        for a, b, _, _ in pairs
        if office_ink[a] is not None and draft_ink[b] is not None
    )
    return round(differences[len(differences) // 2]) if differences else 0


def main():
    office_path, draft_path = sys.argv[1:3]
    moved = int(sys.argv[sys.argv.index("--rise") + 1]) if "--rise" in sys.argv else 0
    office, draft = shaper(office_path), shaper(draft_path)
    office_ink, office_units, office_face = ink(office_path)
    draft_ink, draft_units, _ = ink(draft_path)
    pairs, unequal_counts, characters = glyph_pairs(office_path, draft_path, office, draft, office_face)
    counts = collections.Counter()
    for office_id, draft_id, office_advance, draft_advance in pairs:
        counts["pairs"] += 1
        counts["advance equal" if office_advance == draft_advance else "advance differs"] += 1
        theirs, ours = office_ink[office_id], draft_ink[draft_id]
        ours = ours and (ours[0] + moved, ours[1] + moved)
        if theirs is None or ours is None:
            counts["both empty" if theirs is None and ours is None else "one empty"] += 1
            continue
        scale = office_units / draft_units
        for side, difference in (
            ("bottom", ours[0] * scale - theirs[0]),
            ("top", ours[1] * scale - theirs[1]),
            ("height", (ours[1] - ours[0]) * scale - (theirs[1] - theirs[0])),
        ):
            counts[f"{side} {'equal' if round(difference) == 0 else 'differs by ' + band(difference, office_units) + ' em/100'}"] += 1
    print(f"{characters} characters, 4 contexts; contexts with another glyph count: {unequal_counts}")
    for key in sorted(counts):
        print(f"  {key}: {counts[key]}")


if __name__ == "__main__":
    main()
