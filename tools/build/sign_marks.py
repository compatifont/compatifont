"""sign_marks.py OFFICE DRAFT: the texts of a number sign, one Arabic mark and one to three equal
Arabic digits, shaped by HarfBuzz in both faces: how many give the same advances and offsets of
every glyph, how many differ, and how many have a text without the mark that differs too, for each
count of digits. Prints counts only.

`uv run -q --with fonttools --with uharfbuzz python3 -I -B tools/build/sign_marks.py OFFICE DRAFT`
"""

import sys
import unicodedata

import uharfbuzz as hb
from fontTools.ttLib import TTFont

# The number signs and the Arabic digits of `arabic_observed.py`.
SIGNS = (*range(0x0600, 0x0606), 0x06DD, 0x0890, 0x0891, 0x08E2)
DIGITS = (*range(0x0660, 0x066A), *range(0x06F0, 0x06FA))


def shaper(path):
    font = hb.Font(hb.Face(open(path, "rb").read()))

    def shape(codes):
        buffer = hb.Buffer()
        buffer.add_codepoints(codes)
        buffer.guess_segment_properties()
        hb.shape(font, buffer, {})
        return [(p.x_advance, p.x_offset, p.y_offset) for p in buffer.glyph_positions]

    return shape


def main():
    office, draft = sys.argv[1], sys.argv[2]
    cmap = TTFont(office, lazy=True).getBestCmap()
    both = cmap.keys() & TTFont(draft, lazy=True).getBestCmap().keys()
    marks = [
        c for c in sorted(both) if 0x0600 <= c <= 0x08FF and unicodedata.category(chr(c)) == "Mn"
    ]
    shape_office, shape_draft = shaper(office), shaper(draft)
    for count in (1, 2, 3):
        same = differ = plain = 0
        for sign in (s for s in SIGNS if s in both):
            for digit in (d for d in DIGITS if d in both):
                if shape_office([sign] + [digit] * count) != shape_draft([sign] + [digit] * count):
                    plain += len(marks)
                for mark in marks:
                    text = [sign, mark] + [digit] * count
                    if shape_office(text) == shape_draft(text):
                        same += 1
                    else:
                        differ += 1
        print(
            f"{count} digits: {same} same, {differ} differ, {plain} whose text without the mark differs"
        )


if __name__ == "__main__":
    main()
