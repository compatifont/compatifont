"""own_cmap.py OUT OFFICE FACE...: gives each face of a draft the character coverage of the Office
face of its family and style in OFFICE (the target's font folder), since a code point that one face
maps and the other does not falls back to another font in one drawing only. It removes from every
Unicode subtable of `cmap` each code point that the Office face does not map, and maps each code
point that the Office face maps and the draft does not: to the draft's glyph `fillXXXX` of
`open_draft.py --fill` when it has one, or else to a new empty glyph with the Office advance; a
code point beyond U+FFFF goes into a format 12 subtable (platform 3, encoding 10), made when the
draft has none. Code points of the Arabic blocks that the draft does not map stay unmapped: their
shaping is `arabic_observed.py`'s. Writes each face to OUT under its own file name and prints per
face the counts of code points removed, mapped to a fill glyph, mapped to a new glyph and left.

`uv run -q --with fonttools --with uharfbuzz --with freetype-py python3 -I -B tools/build/own_cmap.py OUT OFFICE FACE...`
"""
import os
import sys

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arabic_ranges  # noqa: E402
import own_vdmx  # noqa: E402


def full_table(font):
    """The draft's format 12 subtable of platform 3, encoding 10, made from its best map when it has none."""
    cmap = font["cmap"]
    for table in cmap.tables:
        if table.platformID == 3 and table.platEncID == 10 and table.format == 12:
            return table
    table = CmapSubtable.newSubtable(12)
    table.platformID, table.platEncID, table.language = 3, 10, 0
    table.cmap = dict(font.getBestCmap())
    cmap.tables.append(table)
    return table


def main(argv):
    if len(argv) < 4:
        sys.exit(__doc__)
    out, office_dir, faces = argv[1], argv[2], argv[3:]
    os.makedirs(out, exist_ok=True)
    office = own_vdmx.office_faces(office_dir)
    for path in faces:
        font = TTFont(path)
        own = office[own_vdmx.names(font)]
        office_cmap, office_hmtx = own.getBestCmap(), own["hmtx"].metrics
        cmap = font.getBestCmap()
        removed = 0
        for table in font["cmap"].tables:
            if table.isUnicode():
                extra = [code for code in table.cmap if code not in office_cmap]
                removed = max(removed, len(extra))
                for code in extra:
                    del table.cmap[code]
        font["glyf"], font["hmtx"]
        vmtx = font["vmtx"].metrics if "vmtx" in font else None
        office_vmtx = own["vmtx"].metrics if "vmtx" in own else None
        order = list(font.getGlyphOrder())
        known = set(order)
        filled = added = left = 0
        mapping = {}
        for code, office_name in sorted(office_cmap.items()):
            if code in cmap:
                continue
            if arabic_ranges.arabic(code):
                left += 1
                continue
            name = f"fill{code:04X}"
            if name in known:
                filled += 1
            else:
                order.append(name)
                known.add(name)
                font["glyf"][name] = TTGlyphPen(None).glyph()
                font["hmtx"].metrics[name] = (office_hmtx[office_name][0], 0)
                if vmtx is not None:
                    vmtx[name] = (
                        office_vmtx[office_name]
                        if office_vmtx is not None
                        else (font["head"].unitsPerEm, 0)
                    )
                added += 1
            mapping[code] = name
        font.setGlyphOrder(order)
        font["glyf"].setGlyphOrder(order)
        font["maxp"].numGlyphs = len(order)
        font["hhea"].numberOfHMetrics = len(order)
        if vmtx is not None:
            font["vhea"].numberOfVMetrics = len(order)
        if any(code > 0xFFFF for code in mapping):
            full_table(font)
        for table in font["cmap"].tables:
            if table.isUnicode():
                for code, name in mapping.items():
                    if code <= 0xFFFF or table.format in (12, 13):
                        table.cmap[code] = name
        font.save(os.path.join(out, os.path.basename(path)))
        print(f"{os.path.basename(path)}: removed {removed}, mapped to a fill glyph {filled}, to a new glyph {added}, left {left}")


if __name__ == "__main__":
    main(sys.argv)
