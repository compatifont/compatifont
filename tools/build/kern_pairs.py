"""The pairs of characters whose kerning differs between a draft and the Office face, as compatifont's
`GPOS.kern` item counts them: every pair of characters that the pair positioning lookups of either
face's feature `kern` cover, shaped by HarfBuzz with each face's default features, comparing the
first glyph's advance change and the second glyph's offsets. Prints the count and the differing
pairs as code points, never a value of the Office face.

`uv run -q --with uharfbuzz --with fonttools python3 -I -B kern_pairs.py OFFICE DRAFT`
"""
import sys

import uharfbuzz as hb
from fontTools.ttLib import TTFont


def covered(path):
    """The characters that the first and second glyphs of the face's `kern` pair lookups cover."""
    font = TTFont(path, lazy=True)
    by_glyph = {}
    for code, name in font.getBestCmap().items():
        by_glyph.setdefault(name, []).append(code)
    gpos = font["GPOS"].table
    first, second = set(), set()
    for record in gpos.FeatureList.FeatureRecord:
        if record.FeatureTag != "kern":
            continue
        for index in record.Feature.LookupListIndex:
            for table in gpos.LookupList.Lookup[index].SubTable:
                table = getattr(table, "ExtSubTable", table)
                if getattr(table, "LookupType", 2) != 2 or not hasattr(table, "Coverage"):
                    continue
                first.update(table.Coverage.glyphs)
                if table.Format == 1:
                    second.update(record.SecondGlyph for pairs in table.PairSet for record in pairs.PairValueRecord)
                else:
                    second.update(table.ClassDef2.classDefs)
    def codes(names):
        return {code for name in names for code in by_glyph.get(name, [])}
    return codes(first), codes(second)


def shaper(path):
    font = hb.Font(hb.Face(open(path, "rb").read()))

    def shape(text):
        buffer = hb.Buffer()
        buffer.add_codepoints(text)
        buffer.guess_segment_properties()
        hb.shape(font, buffer, {})
        first = buffer.glyph_positions[0]
        return [first.x_advance - font.get_glyph_h_advance(buffer.glyph_infos[0].codepoint)] + [
            (p.x_offset, p.y_offset) for p in buffer.glyph_positions[1:]
        ]

    return shape


def main():
    office, draft = sys.argv[1], sys.argv[2]
    (first_a, second_a), (first_b, second_b) = covered(office), covered(draft)
    shared = set(TTFont(office, lazy=True).getBestCmap()) & set(TTFont(draft, lazy=True).getBestCmap())
    firsts, seconds = (first_a | first_b) & shared, (second_a | second_b) & shared
    theirs, ours = shaper(office), shaper(draft)
    differing = [(a, b) for a in sorted(firsts) for b in sorted(seconds) if theirs([a, b]) != ours([a, b])]
    print(f"{len(firsts) * len(seconds)} pairs; {len(differing)} differ")
    for a, b in differing[:50]:
        print(f"  {a:04X} {b:04X}")


if __name__ == "__main__":
    main()
