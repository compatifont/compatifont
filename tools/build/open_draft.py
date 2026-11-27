"""open_draft.py OUT_DIR BASE_DIR OFFICE_DIR [--base arimo|tinos] [--draft N | --release N]
[--as-office] [--fill] [--share]: a
draft of an open font in the place of an Office font, a preview that is never shipped: the four
faces of the base, each with the advances, line values and kerning of the matching face of the
target's Office font, Arial or Times New Roman.
Draft 1 of Arimo CF is built from Arimo 1.33 (`--base arimo`, the default: BASE_DIR holds
Arimo-{Regular,Bold,Italic,BoldItalic}.ttf) and draft 1 of Tinos CF from Tinos 1.34 (`--base
tinos`: Tinos-{Regular,...}.ttf), whose hinting programs go, so that the deltas of `cargo xtask
advance-deltas` alone give their device widths. Arimo CF takes Arial's values, Tinos CF Times New
Roman's. OFFICE_DIR holds the Office font's faces, which the script
finds by their PostScript names (ArialMT, Arial-BoldMT, Arial-ItalicMT, Arial-BoldItalicMT;
TimesNewRomanPSMT, TimesNewRomanPS-BoldMT, TimesNewRomanPS-ItalicMT,
TimesNewRomanPS-BoldItalicMT) and only reads. For each face:

- Arimo's and Tinos's outlines lose their hinting (`fpgm`, `prep`, `cvt `, the glyphs' programs and the tables
  that depend on them, `hdmx`, `LTSH` and `VDMX`);
- each glyph of a character that the Office font maps takes its advance for it, its outline moved by
  half the change so that its side bearings share it, a composite glyph's components moved by
  the difference of the two halves;
- every value of `hhea`, `OS/2`, `post` and `head` that F-Office reads takes the Office font's:
  the line values, the average width, the weight class, `fsSelection`, the x-height and cap height,
  the strikeout, the subscript and superscript sizes and offsets, PANOSE, the first code page
  range, the underline and `macStyle`;
- with --share, each character that the Office font maps to the glyph of another character (such
  as the no-break space and the space) maps to the face's glyph of the lowest of them, so that it
  takes the same kerning pairs;
- the kerning becomes the Office font's `kern` table pairs whose two characters the face maps,
  as a `kern` table and as the `kern` feature of a new `GPOS` (the base's `GPOS` goes);
- with --fill, every composite glyph becomes a simple glyph (so that each glyph can hold a
  program, `cargo xtask advance-deltas`), and each character that the Office font maps and the
  base does not gets an empty glyph with the Office font's advance, so that the face lays out with its width before it has a shape;
- the names become the family `Arimo CF` (`Tinos CF` for Tinos), with the full name `Arimo CF draft 1`
  (`Tinos CF draft 1`) and the style, and the PostScript name `ArimoCFDraft1-STYLE`
  (`TinosCFDraft1-STYLE`); with
  --as-office the Office font's family and PostScript names, for a drawing of F-Office in its
  place, which takes only a face that the target's font listing names, and its version string,
  so that F-Office counts the copy as the target's own face and reads the device widths of its
  program, as it does for no other face; the copyright, the license and every other name stay
  the base's.

--draft N gives the draft's number in its names (by default 1).

--release N makes a finished build instead of a draft: the family's own names with no draft in
them (full name `Arimo CF Bold`, PostScript name `ArimoCF-Bold`), and the version of the Office face
that it matches plus the number N, so that the version says which Office font the build matches:
for Arial's "Version 7.06", the version string "Version 7.06.N", the `head` revision 7.06 and the
release tag `v7.06.N`. It takes neither --draft nor --as-office.

The values of the Office font go only into the faces in OUT_DIR, which stays outside the repository; the
script prints the files and counts only. Needs fontTools
(`uv run -q --with fonttools python3 -I -B open_draft.py ...`).
"""
import os
import re
import sys

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.ttLib.tables._k_e_r_n import KernTable_format_0
from fontTools.ttLib.tables.ttProgram import Program

UPEM = 2048
BASES = {
    "arimo": {"file": "Arimo-{}.ttf", "family": "Arimo CF", "draft": 1, "office": "Arial"},
    "tinos": {"file": "Tinos-{}.ttf", "family": "Tinos CF", "draft": 1, "office": "Times New Roman"},
}
HINTING = ("fpgm", "prep", "cvt ", "hdmx", "LTSH", "VDMX")
STYLES = (("regular", "Regular"), ("bold", "Bold"), ("italic", "Italic"), ("bolditalic", "Bold Italic"))
OFFICE = {
    "Arial": ("arial", ("ArialMT", "Arial-BoldMT", "Arial-ItalicMT", "Arial-BoldItalicMT")),
    "Times New Roman": ("times", ("TimesNewRomanPSMT", "TimesNewRomanPS-BoldMT", "TimesNewRomanPS-ItalicMT",
                                  "TimesNewRomanPS-BoldItalicMT")),
}
FACE_VALUES = {
    "hhea": ("ascent", "descent", "lineGap"),
    "OS/2": ("xAvgCharWidth", "usWeightClass", "fsSelection", "sTypoAscender", "sTypoDescender",
             "sTypoLineGap", "usWinAscent", "usWinDescent", "sxHeight", "sCapHeight", "yStrikeoutSize",
             "yStrikeoutPosition", "ySubscriptXSize", "ySubscriptYSize", "ySubscriptXOffset",
             "ySubscriptYOffset", "ySuperscriptXSize", "ySuperscriptYSize", "ySuperscriptXOffset",
             "ySuperscriptYOffset", "panose", "ulCodePageRange1"),
    "post": ("underlinePosition", "underlineThickness"),
    "head": ("macStyle",),
}


def office_faces(folder, office):
    """The files of the faces of `office` in `folder`, by PostScript name."""
    word, names = OFFICE[office]
    found = {}
    for name in sorted(os.listdir(folder)):
        if word not in name.lower() or not name.lower().endswith(".ttf"):
            continue
        font = TTFont(os.path.join(folder, name), lazy=True)
        postscript = font["name"].getDebugName(6)
        if postscript in names and postscript not in found:
            found[postscript] = os.path.join(folder, name)
    return found


def set_advances(font, office):
    """the Office font's advance for each glyph of a character that both map; returns the glyphs changed."""
    cmap, office_cmap = font.getBestCmap(), office.getBestCmap()
    hmtx, office_hmtx, glyf = font["hmtx"].metrics, office["hmtx"].metrics, font["glyf"]
    shifts = {}
    for code, name in cmap.items():
        other = office_cmap.get(code)
        if other is None or name in shifts:
            continue
        advance = office_hmtx[other][0]
        shifts[name] = (advance - hmtx[name][0]) // 2
        hmtx[name] = (advance, hmtx[name][1])
    for name, shift in shifts.items():
        glyph = glyf[name]
        if glyph.isComposite():
            for component in glyph.components:
                component.x += shift - shifts.get(component.glyphName, 0)
        elif glyph.numberOfContours > 0:
            glyph.coordinates.translate((shift, 0))
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        glyph.recalcBounds(glyf)
        advance = hmtx[name][0]
        hmtx[name] = (advance, getattr(glyph, "xMin", 0) if glyph.numberOfContours else 0)
    return len(shifts)


def unhint(font):
    """The face without its hinting program and the tables that depend on it."""
    for tag in HINTING:
        if tag in font:
            del font[tag]
    glyf = font["glyf"]
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        if hasattr(glyph, "program"):
            glyph.program = Program()
            glyph.program.fromBytecode(b"")
    maxp = font["maxp"]
    for field in ("maxZones", "maxTwilightPoints", "maxStorage", "maxFunctionDefs", "maxInstructionDefs",
                  "maxStackElements", "maxSizeOfInstructions"):
        setattr(maxp, field, 1 if field == "maxZones" else 0)


def decompose(font):
    """Each composite glyph as a simple glyph with its components' points."""
    glyf = font["glyf"]
    count = 0
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        if not glyph.isComposite():
            continue
        coordinates, ends, flags = glyph.getCoordinates(glyf)
        simple = Glyph()
        simple.numberOfContours = len(ends)
        simple.coordinates, simple.endPtsOfContours, simple.flags = coordinates, list(ends), flags
        simple.program = Program()
        simple.program.fromBytecode(b"")
        simple.recalcBounds(glyf)
        glyf[name] = simple
        count += 1
    return count


def add_glyph(font, name, codes, glyph, advance):
    font.setGlyphOrder(font.getGlyphOrder() + [name])
    font["glyf"].glyphs[name] = glyph
    font["glyf"].glyphOrder = font.getGlyphOrder()
    glyph.recalcBounds(font["glyf"])
    font["hmtx"].metrics[name] = (advance, getattr(glyph, "xMin", 0) if glyph.numberOfContours else 0)
    for table in font["cmap"].tables:
        if table.isUnicode():
            for code in codes:
                if code <= 0xFFFF or table.format in (12, 13):
                    table.cmap[code] = name


def fill(font, office):
    """An empty glyph with the Office font's advance for each character that the Office font maps
    and the face does not; returns the count."""
    cmap, office_cmap, office_hmtx = font.getBestCmap(), office.getBestCmap(), office["hmtx"].metrics
    empty = 0
    for code, name in sorted(office_cmap.items()):
        if code in cmap:
            continue
        glyph = Glyph()
        glyph.numberOfContours = 0
        add_glyph(font, f"fill{code:04X}", [code], glyph, office_hmtx[name][0])
        empty += 1
    font["maxp"].numGlyphs = len(font.getGlyphOrder())
    font["hhea"].numberOfHMetrics = len(font.getGlyphOrder())
    return empty


def set_face_values(font, office):
    """the Office font's values of every field of `hhea`, `OS/2`, `post` and `head` that F-Office reads."""
    for table, fields in FACE_VALUES.items():
        for field in fields:
            setattr(font[table], field, getattr(office[table], field))


def share(font, office):
    """each character that the Office font maps to the glyph of another character mapped to this
    face's glyph of the lowest such character; returns the characters moved."""
    cmap, office_cmap = font.getBestCmap(), office.getBestCmap()
    first = {}
    for code in sorted(office_cmap):
        first.setdefault(office_cmap[code], code)
    moved = {}
    for code, name in office_cmap.items():
        lowest = first[name]
        if lowest != code and lowest in cmap and code in cmap and cmap[code] != cmap[lowest]:
            moved[code] = cmap[lowest]
    for table in font["cmap"].tables:
        if table.isUnicode():
            for code, name in moved.items():
                if code in table.cmap:
                    table.cmap[code] = name
    return len(moved)


def set_kerning(font, office):
    """the Office font's kern table pairs by character, as a kern table and a GPOS kern feature."""
    cmap = font.getBestCmap()
    by_glyph = {}
    for code, name in office.getBestCmap().items():
        by_glyph.setdefault(name, code)
    pairs = {}
    for table in office["kern"].kernTables:
        for (left, right), value in table.kernTable.items():
            a, b = by_glyph.get(left), by_glyph.get(right)
            if a in cmap and b in cmap:
                pairs[(cmap[a], cmap[b])] = value
    kern = newTable("kern")
    kern.version = 0
    subtable = KernTable_format_0()
    subtable.version, subtable.coverage, subtable.format = 0, 1, 0
    subtable.kernTable = dict(pairs)
    kern.kernTables = [subtable]
    font["kern"] = kern
    if "GPOS" in font:
        del font["GPOS"]
    rules = "\n".join(f"  pos \\{a} \\{b} {v};" for (a, b), v in sorted(pairs.items()))
    addOpenTypeFeaturesFromString(font, f"languagesystem DFLT dflt;\nlanguagesystem latn dflt;\n"
                                        f"feature kern {{\n{rules}\n}} kern;\n", tables=["GPOS"])
    return len(pairs)


def set_names(font, family, style, postscript, full):
    table = font["name"]
    for record in list(table.names):
        if record.nameID in (1, 2, 3, 4, 6, 16, 17):
            table.removeNames(nameID=record.nameID)
    plain = style if style in ("Regular", "Bold", "Italic", "Bold Italic") else "Regular"
    for name_id, value in ((1, family), (2, plain), (3, f"{postscript};{full}"),
                           (4, f"{full} {style}"), (6, postscript)):
        table.setName(value, name_id, 3, 1, 0x409)
        table.setName(value, name_id, 1, 0, 0)


def office_version(office):
    """The version of the Office face `office` as major.minor with two digits, from its version
    string, or else from its `head` revision."""
    match = re.search(r"(\d+)\.(\d+)", office["name"].getDebugName(5) or "")
    if match:
        return f"{int(match.group(1))}.{match.group(2)[:2].ljust(2, '0')}"
    return f"{office['head'].fontRevision:.2f}"


def set_version(font, version, number, postscript):
    """The version string `Version VERSION.NUMBER`, the unique name `VERSION.NUMBER;POSTSCRIPT`
    and the `head` revision VERSION."""
    for platform, encoding, language in ((3, 1, 0x409), (1, 0, 0)):
        font["name"].setName(f"Version {version}.{number}", 5, platform, encoding, language)
        font["name"].setName(f"{version}.{number};{postscript}", 3, platform, encoding, language)
    font["head"].fontRevision = float(version)


def main(argv):
    args = argv[1:]
    as_office, filled = "--as-office" in args, "--fill" in args
    shared = "--share" in args
    args = [arg for arg in args if arg not in ("--as-office", "--fill", "--share")]
    values = {"--base": "arimo", "--draft": None, "--release": None}
    for flag in values:
        if flag in args:
            at = args.index(flag)
            values[flag] = args[at + 1]
            del args[at:at + 2]
    base = values["--base"]
    if base not in BASES:
        sys.exit(__doc__)
    chosen = dict(BASES[base])
    release = int(values["--release"]) if values["--release"] is not None else None
    if release is not None and (as_office or values["--draft"] is not None):
        sys.exit(__doc__)
    number = int(values["--draft"]) if values["--draft"] is not None else chosen["draft"]
    if release is None:
        chosen["full"] = f"{chosen['family']} draft {number}"
        chosen["postscript"] = f"{chosen['family'].replace(' ', '')}Draft{number}"
    else:
        chosen["full"] = chosen["family"]
        chosen["postscript"] = chosen["family"].replace(" ", "")
    family = chosen["office"] if as_office else chosen["family"]
    if len(args) != 3:
        sys.exit(__doc__)
    out, base_dir, office_dir = args
    os.makedirs(out, exist_ok=True)
    offices = office_faces(office_dir, chosen["office"])
    for (_, style), postscript in zip(STYLES, OFFICE[chosen["office"]][1]):
        if postscript not in offices:
            sys.exit(f"no face {postscript} in {office_dir}")
        office = TTFont(offices[postscript])
        font = TTFont(os.path.join(base_dir, chosen["file"].format(style.replace(" ", ""))))
        unhint(font)
        if font["head"].unitsPerEm != UPEM:
            scale_upem(font, UPEM)
        extra = f"\t{share(font, office)} shared" if shared else ""
        advances = set_advances(font, office)
        if filled:
            decomposed = decompose(font)
            empty = fill(font, office)
            extra += f"\t{decomposed} decomposed\t{empty} empty"
        set_face_values(font, office)
        pairs = set_kerning(font, office)
        own = f"{chosen['postscript']}-{style.replace(' ', '')}"
        set_names(font, family, style, postscript if as_office else own, chosen["full"])
        if release is not None:
            set_version(font, office_version(office), release, own)
        if as_office:
            version = office["name"].getDebugName(5)
            for platform, encoding, language in ((3, 1, 0x409), (1, 0, 0)):
                font["name"].setName(version, 5, platform, encoding, language)
        name = f"{chosen['postscript']}-{style.replace(' ', '')}.ttf"
        path = os.path.join(out, name)
        font.save(path)
        print(f"{name}\t{advances} advances\t{pairs} kerning pairs{extra}")


if __name__ == "__main__":
    main(sys.argv)
