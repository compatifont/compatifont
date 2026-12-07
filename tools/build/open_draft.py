"""open_draft.py OUT_DIR BASE_DIR OFFICE_DIR [--base BASE] [--draft N | --release N]
[--as-office] [--fill] [--share]: a draft of an open font in the place of an Office font, a
preview that is never shipped: a face of the base for each face of the Office font, each with the
advances, line values and kerning of the matching Office face. BASE is arimo, arimo-narrow,
arimo-black, tinos, carlito, caladea, caladea-math, intos, intos-display, cousine, gelasio,
selawik or comic-relief.

Arimo CF is built from Arimo (`--base arimo`, the default: BASE_DIR holds
Arimo-{Regular,Bold,Italic,BoldItalic}.ttf) and takes Arial's values; Arimo Narrow CF from
Arimo's faces squeezed across by step 0 of the build (`--base arimo-narrow`) and takes Arial
Narrow's; Arimo Black CF from Arimo's variable weight face extrapolated beyond Bold by step 0 of
the build (`--base arimo-black`) and takes Arial Black's, its one face; Tinos CF from Tinos
(`--base tinos`) and takes Times New Roman's; Celeborn CF from Carlito (`--base carlito`) and
takes Calibri's; Caladea CF from Caladea (`--base caladea`) and takes Cambria's; Caladea Math CF
from Caladea's Regular (`--base caladea-math`) and takes Cambria Math's, its one face; Intos CF
from Intos (`--base intos`) and takes Aptos's; Intos Display CF from Intos Display
(`--base intos-display`) and takes Aptos Display's, in Regular, Bold and Italic only, as Aptos
Display has no Bold Italic; Curunír CF from Cousine (`--base cousine`) and takes Courier New's;
Gelasio CF from Gelasio (`--base gelasio`) and takes Georgia's; Sindar CF from Selawik
(`--base selawik`) and takes Segoe UI's; Comic Relief CF from Comic Relief (`--base
comic-relief`) and takes Comic Sans MS's. Selawik and Comic Relief have no italic faces: step 0
of the build slants their upright faces into them.
The bases' hinting programs go, so that the deltas of `advance_deltas.py` alone give their device
widths. OFFICE_DIR holds the Office font's faces, which the script finds by their PostScript
names (ArialMT, Arial-BoldMT, ...; ArialNarrow, ArialNarrow-Bold, ...; TimesNewRomanPSMT, ...;
Calibri, Calibri-Bold, ...; Cambria, Cambria-Bold, ...; CambriaMath; Aptos, Aptos-Bold, ...;
AptosDisplay, AptosDisplay-Bold, ...; CourierNewPSMT, CourierNewPS-BoldMT, ...; Georgia,
Georgia-Bold, ...; SegoeUI, SegoeUI-Bold, ...; ComicSansMS, ComicSansMS-Bold, ...) and only reads.
For each face:

- the base's outlines lose their hinting (`fpgm`, `prep`, `cvt `, the glyphs' programs and the
  tables that depend on them, `hdmx`, `LTSH` and `VDMX`), the vertical metrics (`vhea`,
  `vmtx`) go when the Office face has none (Intos has them, Aptos not), and so do `GSUB`, `GPOS`
  and `GDEF` (Arial Narrow has none of them and lays out by its `kern` table alone);
- each glyph of a character that the Office font maps takes its advance for it, its outline moved
  by half the change so that its side bearings share it, a composite glyph's components moved by
  the difference of the two halves;
- every value of `hhea`, `OS/2`, `post` and `head` that a layout engine reads takes the Office
  font's: the line values, the average width, the weight class, `fsSelection`, the x-height and
  cap height, the strikeout, the subscript and superscript sizes and offsets, PANOSE, both code
  page ranges, the underline, the italic angle and `macStyle`;
- the face gets a format 12 `cmap` subtable when the Office font maps a character beyond U+FFFF
  and the base has no subtable to hold it (Caladea, for Cambria Math's math letters);
- with --share, each character that the Office font maps to the glyph of another character (such
  as the no-break space and the space, or the hyphens U+2010 and U+2011 and the hyphen-minus) maps
  to the face's glyph of the lowest of them that the face maps, also when the face lacks it, so
  that it takes the same outline and kerning pairs;
- the kerning becomes the Office font's `kern` table pairs whose two characters the face maps, as
  a `kern` table (none when the Office font has no `kern` table, such as Courier New), and the
  `GPOS` (the base's goes) either the `kern` feature of those pairs (Arimo, Tinos) or, for a base
  whose Office font kerns most pairs only in `GPOS` (Carlito), the
  Office font's own pair lookups of the feature `kern` in each script and language, each glyph in
  them replaced by the face's glyphs of the same characters (a face glyph stands for the Office
  glyph of its lowest character that both map; glyphs of characters that the face lacks drop out);
  a base whose own `GSUB` and `GPOS` already shape as the Office font does (Intos, whose `GPOS`
  holds Aptos's kerning and mark places) keeps both, and takes only the `kern` table;
- with --fill, every composite glyph becomes a simple glyph (so that each glyph can hold a
  program, `advance_deltas.py`), and each character that the Office font maps and the base does
  not gets an empty glyph with the Office font's advance, so that the face lays out with its width
  before it has a shape;
- the names become the font's family (`Arimo CF`, `Tinos CF`, `Celeborn CF`), with the full name
  `FAMILY draft N` and the style, and the PostScript name `FAMILYDraftN-STYLE` without spaces
  and accents (`names.plain`);
  with --as-office the Office font's family and PostScript names and its version string, for the
  measuring steps, whose layout engine reads the device widths of the program of a face only when
  it counts the face as the Office font's own; the copyright, the license and every other name
  stay the base's;
- a base that stores no glyph names (`post` format 3, as Carlito) gets the names that fontTools
  gives its glyphs stored as `post` format 2, so that the names that the later steps give their
  own glyphs stay the same after each step saves and reads the face again.

--draft N gives the draft's number in its names (by default 1).

--release N makes a finished build instead of a draft: the family's own names with no draft in
them (full name `Arimo CF Bold`, PostScript name `ArimoCF-Bold`), and the version of the Office
face that it matches plus the number N, so that the version says which Office font the build
matches: for Arial's "Version 7.06", the version string "Version 7.06.N", the `head` revision 7.06
and the release tag `v7.06.N`. It takes neither --draft nor --as-office.

The values of the Office font go only into the faces in OUT_DIR, which stays outside the
repository; the script prints the files and counts only. Needs fontTools
(`uv run -q --with fonttools python3 -I -B open_draft.py ...`).
"""

import argparse
import copy
import os
import re
import sys
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.subset import Options as SubsetOptions
from fontTools.subset import Subsetter
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.ttLib.tables._k_e_r_n import KernTable_format_0
from fontTools.ttLib.tables.ttProgram import Program

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import names

UPEM = 2048
HINTING = ("fpgm", "prep", "cvt ", "hdmx", "LTSH", "VDMX")
STYLES = ("Regular", "Bold", "Italic", "Bold Italic")
MAXP_LIMITS = (
    "maxTwilightPoints",
    "maxStorage",
    "maxFunctionDefs",
    "maxInstructionDefs",
    "maxStackElements",
    "maxSizeOfInstructions",
)
FACE_VALUES = {
    "hhea": ("ascent", "descent", "lineGap"),
    "OS/2": (
        "xAvgCharWidth",
        "usWeightClass",
        "usWidthClass",
        "fsSelection",
        "sTypoAscender",
        "sTypoDescender",
        "sTypoLineGap",
        "usWinAscent",
        "usWinDescent",
        "sxHeight",
        "sCapHeight",
        "yStrikeoutSize",
        "yStrikeoutPosition",
        "ySubscriptXSize",
        "ySubscriptYSize",
        "ySubscriptXOffset",
        "ySubscriptYOffset",
        "ySuperscriptXSize",
        "ySuperscriptYSize",
        "ySuperscriptXOffset",
        "ySuperscriptYOffset",
        "panose",
        "ulCodePageRange1",
        "ulCodePageRange2",
    ),
    "post": ("underlinePosition", "underlineThickness", "italicAngle"),
    "head": ("macStyle",),
}
# The first `OS/2` version with every field of the later ones; an older version lacks `sxHeight`,
# `sCapHeight` and the fields after them.
OS2_FIELDS_COMPLETE = 2
# The vertical metrics tables, which a face keeps only when its Office face has them.
VERTICAL = ("vhea", "vmtx")
# The layout tables, which a face keeps only when its Office face has them: a face without them
# lays out by its `kern` table alone, as Arial Narrow does; a base with a `MATH` table (such as
# DejaVu Sans Condensed) drops it when its Office face has none.
LAYOUT = ("GSUB", "GPOS", "GDEF", "MATH")
# The lookup types of pair positioning in `GPOS`, alone and inside an extension.
PAIR, EXTENSION = 2, 9
NAME_PLATFORMS = ((3, 1, 0x409), (1, 0, 0))


@dataclass(frozen=True)
class Office:
    """A closed font: the word that its files' names hold and the PostScript name of each style
    that its open font takes from it, in the order of STYLES: Aptos Display names three, as it has
    no Bold Italic face."""

    word: str
    postscript: tuple[str, ...]


@dataclass(frozen=True)
class Base:
    """An open base: its files, the family that it becomes, the Office font whose values it takes,
    whether its `GPOS` kerning is the Office font's own pair lookups, and whether it keeps its own
    `GSUB` and `GPOS`, which shape as the Office font does."""

    file: str
    family: str
    office: str
    gpos_kerning: bool = False
    own_layout: bool = False


OFFICE = {
    "Arial": Office("arial", ("ArialMT", "Arial-BoldMT", "Arial-ItalicMT", "Arial-BoldItalicMT")),
    "Arial Narrow": Office(
        "arialn",
        ("ArialNarrow", "ArialNarrow-Bold", "ArialNarrow-Italic", "ArialNarrow-BoldItalic"),
    ),
    "Arial Black": Office("ariblk", ("Arial-Black",)),
    "Times New Roman": Office(
        "times",
        (
            "TimesNewRomanPSMT",
            "TimesNewRomanPS-BoldMT",
            "TimesNewRomanPS-ItalicMT",
            "TimesNewRomanPS-BoldItalicMT",
        ),
    ),
    "Calibri": Office(
        "calibri", ("Calibri", "Calibri-Bold", "Calibri-Italic", "Calibri-BoldItalic")
    ),
    "Cambria": Office(
        "cambria", ("Cambria", "Cambria-Bold", "Cambria-Italic", "Cambria-BoldItalic")
    ),
    "Aptos": Office("aptos", ("Aptos", "Aptos-Bold", "Aptos-Italic", "Aptos-BoldItalic")),
    "Aptos Display": Office(
        "aptos-display", ("AptosDisplay", "AptosDisplay-Bold", "AptosDisplay-Italic")
    ),
    "Cambria Math": Office("cambria", ("CambriaMath",)),
    "Courier New": Office(
        "cour",
        (
            "CourierNewPSMT",
            "CourierNewPS-BoldMT",
            "CourierNewPS-ItalicMT",
            "CourierNewPS-BoldItalicMT",
        ),
    ),
    "Georgia": Office(
        "georgia", ("Georgia", "Georgia-Bold", "Georgia-Italic", "Georgia-BoldItalic")
    ),
    "Segoe UI": Office(
        "segoeui", ("SegoeUI", "SegoeUI-Bold", "SegoeUI-Italic", "SegoeUI-BoldItalic")
    ),
    "Comic Sans MS": Office(
        "comic",
        ("ComicSansMS", "ComicSansMS-Bold", "ComicSansMS-Italic", "ComicSansMS-BoldItalic"),
    ),
    "Tahoma": Office("tahoma", ("Tahoma", "Tahoma-Bold")),
    "Verdana": Office(
        "verdana", ("Verdana", "Verdana-Bold", "Verdana-Italic", "Verdana-BoldItalic")
    ),
    "Yu Gothic": Office("yugoth", ("YuGothic-Regular", "YuGothic-Bold")),
    "MS Gothic": Office("msgothic", ("MS-Gothic",)),
    "MS Mincho": Office("msmincho", ("MS-Mincho",)),
    "SimSun": Office("simsun", ("SimSun",)),
    "SimHei": Office("simhei", ("SimHei",)),
    "PMingLiU": Office("mingliu", ("PMingLiU",)),
    "Microsoft YaHei": Office("msyh", ("MicrosoftYaHei", "MicrosoftYaHei-Bold")),
    "Microsoft JhengHei": Office("msjh", ("MicrosoftJhengHeiRegular", "MicrosoftJhengHeiBold")),
    "DengXian": Office("deng", ("DengXian-Regular", "DengXian-Bold")),
    "Malgun Gothic": Office("malgun", ("MalgunGothic", "MalgunGothicBold")),
    "Leelawadee UI": Office("leela", ("LeelawadeeUI", "LeelawadeeUI-Bold")),
}
BASES = {
    "arimo": Base("Arimo-{}.ttf", "Arimo CF", "Arial"),
    "arimo-narrow": Base("Arimo-{}.ttf", "Arimo Narrow CF", "Arial Narrow"),
    "arimo-black": Base("Arimo-{}.ttf", "Arimo Black CF", "Arial Black", gpos_kerning=True),
    "tinos": Base("Tinos-{}.ttf", "Tinos CF", "Times New Roman"),
    "carlito": Base("Carlito-{}.ttf", "Celeborn CF", "Calibri", gpos_kerning=True),
    "caladea": Base("Caladea-{}.ttf", "Caladea CF", "Cambria", gpos_kerning=True),
    "caladea-math": Base("Caladea-{}.ttf", "Caladea Math CF", "Cambria Math", gpos_kerning=True),
    "intos": Base("Intos-{}.ttf", "Intos CF", "Aptos", own_layout=True),
    "intos-display": Base(
        "IntosDisplay-{}.ttf", "Intos Display CF", "Aptos Display", own_layout=True
    ),
    "cousine": Base("Cousine-{}.ttf", "Curunír CF", "Courier New", gpos_kerning=True),
    "gelasio": Base("Gelasio-{}.ttf", "Gelasio CF", "Georgia", gpos_kerning=True),
    "selawik": Base("Selawik-{}.ttf", "Sindar CF", "Segoe UI", gpos_kerning=True),
    "comic-relief": Base(
        "ComicRelief-{}.ttf", "Comic Relief CF", "Comic Sans MS", gpos_kerning=True
    ),
    "dejavu-condensed": Base(
        "DejaVuSansCondensed-{}.ttf", "Tulkas CF", "Tahoma", gpos_kerning=True
    ),
    "dejavu-sans": Base("DejaVuSans-{}.ttf", "Varda CF", "Verdana", gpos_kerning=True),
    "noto-sans-jp": Base("NotoSansJP-{}.ttf", "Noto Sans JP CF", "Yu Gothic", gpos_kerning=True),
    "noto-gothic-jp": Base(
        "NotoGothicJP-{}.ttf", "Noto Gothic JP CF", "MS Gothic", gpos_kerning=True
    ),
    "noto-serif-jp": Base("NotoSerifJP-{}.ttf", "Noto Serif JP CF", "MS Mincho", gpos_kerning=True),
    "noto-serif-sc": Base("NotoSerifSC-{}.ttf", "Noto Serif SC CF", "SimSun", gpos_kerning=True),
    "noto-hei-sc": Base("NotoHeiSC-{}.ttf", "Noto Hei SC CF", "SimHei", gpos_kerning=True),
    "noto-serif-tc": Base("NotoSerifTC-{}.ttf", "Noto Serif TC CF", "PMingLiU", gpos_kerning=True),
    "noto-sans-sc": Base(
        "NotoSansSC-{}.ttf", "Noto Sans SC CF", "Microsoft YaHei", gpos_kerning=True
    ),
    "noto-sans-tc": Base(
        "NotoSansTC-{}.ttf", "Noto Sans TC CF", "Microsoft JhengHei", gpos_kerning=True
    ),
    "noto-clean-sc": Base("NotoCleanSC-{}.ttf", "Noto Clean SC CF", "DengXian", gpos_kerning=True),
    "noto-sans-kr": Base(
        "NotoSansKR-{}.ttf", "Noto Sans KR CF", "Malgun Gothic", gpos_kerning=True
    ),
    "plumeria": Base("NotoSans-{}.ttf", "Plumeria CF", "Leelawadee UI", gpos_kerning=True),
}


def table(font: TTFont, tag: str) -> Any:  # noqa: ANN401 - fontTools does not type its tables
    """The table `tag` of `font`."""
    return font[tag]


def ot_table(name: str) -> Any:  # noqa: ANN401 - fontTools makes these classes at run time
    """A new, empty OpenType table record of the class `name`."""
    return getattr(otTables, name)()


def best_cmap(font: TTFont) -> dict[int, str]:
    """The face's best Unicode character map."""
    return font.getBestCmap() or {}


def office_faces(folder: str, office: str) -> dict[str, str]:
    """The files of the faces of `office` in `folder`, by PostScript name."""
    closed = OFFICE[office]
    found: dict[str, str] = {}
    for name in sorted(os.listdir(folder)):
        if closed.word not in name.lower() or not name.lower().endswith(".ttf"):
            continue
        postscript = table(TTFont(os.path.join(folder, name), lazy=True), "name").getDebugName(6)
        if postscript in closed.postscript and postscript not in found:
            found[postscript] = os.path.join(folder, name)
    return found


def clone_glyph(font: TTFont, source: str, code: int) -> str:
    """A copy of glyph `source` under a fresh name for `code`, remapping `code` in Unicode cmaps."""
    name = f"{source}.u{code:04X}"
    glyf, hmtx = table(font, "glyf"), table(font, "hmtx").metrics
    # Decompile `vmtx` before extending the glyph order / `maxp.numGlyphs`.
    vmtx = table(font, "vmtx").metrics if "vmtx" in font else None
    order = [*font.getGlyphOrder(), name]
    font.setGlyphOrder(order)
    glyf.glyphs[name] = copy.deepcopy(glyf[source])
    glyf.glyphOrder = order
    hmtx[name] = hmtx[source]
    table(font, "maxp").numGlyphs = len(order)
    table(font, "hhea").numberOfHMetrics = len(order)
    if vmtx is not None:
        vmtx[name] = vmtx.get(source, (UPEM, 0))
        table(font, "vhea").numberOfVMetrics = len(order)
    for subtable in table(font, "cmap").tables:
        if subtable.isUnicode() and (code <= 0xFFFF or subtable.format in (12, 13)):
            subtable.cmap[code] = name
    return name


def set_advances(font: TTFont, office: TTFont) -> int:
    """The Office font's advance for each glyph of a character that both map, splitting a shared
    base glyph when two Office characters give it different advances; returns the glyphs changed."""
    office_cmap, office_hmtx = best_cmap(office), table(office, "hmtx").metrics
    hmtx, glyf = table(font, "hmtx").metrics, table(font, "glyf")
    shifts: dict[str, int] = {}
    for code, name in sorted(best_cmap(font).items()):
        other = office_cmap.get(code)
        if other is None:
            continue
        advance = office_hmtx[other][0]
        if name in shifts:
            if hmtx[name][0] == advance:
                continue
            name = clone_glyph(font, name, code)
        shifts[name] = (advance - hmtx[name][0]) // 2
        hmtx[name] = (advance, hmtx[name][1])
    for name, shift in shifts.items():
        move(glyf[name], shift, shifts)
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        glyph.recalcBounds(glyf)
        hmtx[name] = (hmtx[name][0], getattr(glyph, "xMin", 0) if glyph.numberOfContours else 0)
    return len(shifts)


def move(glyph: Any, shift: int, shifts: dict[str, int]) -> None:  # noqa: ANN401
    """`glyph` moved across by `shift`, a composite's components each by the difference from the
    shift of its own glyph."""
    if glyph.isComposite():
        for component in glyph.components:
            component.x += shift - shifts.get(component.glyphName, 0)
    elif glyph.numberOfContours > 0:
        glyph.coordinates.translate((shift, 0))


def unhint(font: TTFont) -> None:
    """The face without its hinting program and the tables that depend on it."""
    for tag in HINTING:
        if tag in font:
            del font[tag]
    glyf = table(font, "glyf")
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        if hasattr(glyph, "program"):
            glyph.program = empty_program()
    maxp = table(font, "maxp")
    maxp.maxZones = 1
    for field in MAXP_LIMITS:
        setattr(maxp, field, 0)


def empty_program() -> Program:
    program = Program()
    program.fromBytecode(b"")
    return program


def decompose(font: TTFont) -> int:
    """Each composite glyph as a simple glyph with its components' points; returns the count."""
    glyf = table(font, "glyf")
    count = 0
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        if not glyph.isComposite():
            continue
        coordinates, ends, flags = glyph.getCoordinates(glyf)
        simple: Any = Glyph()
        simple.numberOfContours = len(ends)
        simple.coordinates, simple.endPtsOfContours, simple.flags = coordinates, list(ends), flags
        simple.program = empty_program()
        simple.recalcBounds(glyf)
        glyf[name] = simple
        count += 1
    return count


def add_glyph(
    font: TTFont, name: str, code: int, advance: int, vertical: tuple[int, int] | None = None
) -> None:
    """An empty glyph `name` for the character `code` with the advance `advance`."""
    glyf = table(font, "glyf")
    hmtx = table(font, "hmtx").metrics
    vmtx = table(font, "vmtx").metrics if "vmtx" in font else None
    glyph: Any = Glyph()
    glyph.numberOfContours = 0
    order = [*font.getGlyphOrder(), name]
    font.setGlyphOrder(order)
    glyf.glyphs[name] = glyph
    glyf.glyphOrder = order
    glyph.recalcBounds(glyf)
    hmtx[name] = (advance, 0)
    if vmtx is not None:
        vmtx[name] = vertical or (UPEM, 0)
        table(font, "vhea").numberOfVMetrics = len(order)
    for subtable in table(font, "cmap").tables:
        if subtable.isUnicode() and (code <= 0xFFFF or subtable.format in (12, 13)):
            subtable.cmap[code] = name


MAX_GLYPHS = 65535


def prune_to_office(font: TTFont, office: TTFont, keep_layout: bool = False) -> int:
    """Subsets `font` to the code points mapped by `office`, keeping glyph names and vertical
    tables; returns the number of glyphs removed."""
    before = len(font.getGlyphOrder())
    options = SubsetOptions()
    options.glyph_names = True
    options.notdef_outline = True
    options.hinting = False
    options.layout_features = ["*"] if keep_layout else []
    options.drop_tables = []
    subsetter = Subsetter(options)
    subsetter.populate(unicodes=set(best_cmap(office)))
    subsetter.subset(font)
    return before - len(font.getGlyphOrder())


def fill(font: TTFont, office: TTFont) -> int:
    """An empty glyph with the Office font's advance for each character that the Office font maps
    and the face does not; returns the count."""
    cmap, office_hmtx = best_cmap(font), table(office, "hmtx").metrics
    office_vmtx = table(office, "vmtx").metrics if "vmtx" in office else None
    missing = [(code, name) for code, name in sorted(best_cmap(office).items()) if code not in cmap]
    for code, name in missing:
        vertical = office_vmtx[name] if office_vmtx is not None else None
        add_glyph(font, f"fill{code:04X}", code, office_hmtx[name][0], vertical)
    table(font, "maxp").numGlyphs = len(font.getGlyphOrder())
    table(font, "hhea").numberOfHMetrics = len(font.getGlyphOrder())
    return len(missing)


def set_vertical(font: TTFont, office: TTFont) -> None:
    """Copies `vhea` line fields and per-character `vmtx` metrics from `office` when `office` has
    both vertical tables."""
    if "vhea" not in office or "vmtx" not in office:
        return
    order = font.getGlyphOrder()
    if "vhea" not in font or "vmtx" not in font:
        font["vhea"] = copy.deepcopy(table(office, "vhea"))
        vmtx_table: Any = newTable("vmtx")
        vmtx_table.metrics = {name: (UPEM, 0) for name in order}
        font["vmtx"] = vmtx_table
    vhea, office_vhea = table(font, "vhea"), table(office, "vhea")
    for field in ("ascent", "descent", "lineGap"):
        setattr(vhea, field, getattr(office_vhea, field))
    vmtx, office_vmtx = table(font, "vmtx").metrics, table(office, "vmtx").metrics
    office_cmap = best_cmap(office)
    for code, name in best_cmap(font).items():
        other = office_cmap.get(code)
        if other is not None:
            vmtx[name] = office_vmtx[other]
    vhea.numberOfVMetrics = len(order)


def set_face_values(font: TTFont, office: TTFont) -> None:
    """The Office font's values of every field of `hhea`, `OS/2`, `post` and `head` that a layout
    engine reads, and its `OS/2` version when one face is below version 2 and the other is at or
    above it: Arial Narrow's `OS/2` is version 1 without `sxHeight` and `sCapHeight`, whereas
    DejaVu Sans Condensed's is version 1 while Tahoma's is version 4 with both fields."""
    ours, theirs = table(font, "OS/2"), table(office, "OS/2")
    if theirs.version < min(ours.version, OS2_FIELDS_COMPLETE):
        ours.version = theirs.version
    elif ours.version < OS2_FIELDS_COMPLETE <= theirs.version:
        ours.version = OS2_FIELDS_COMPLETE
        for extra in ("usDefaultChar", "usBreakChar", "usMaxContext"):
            setattr(ours, extra, getattr(theirs, extra, 0))
    for tag, fields in FACE_VALUES.items():
        for field in fields:
            if hasattr(table(office, tag), field):
                setattr(table(font, tag), field, getattr(table(office, tag), field))


def share(font: TTFont, office: TTFont) -> int:
    """Each character that the Office font maps to the glyph of another character mapped to this
    face's glyph of the lowest such character that the face maps, also when the face lacks it;
    returns the characters moved."""
    cmap, office_cmap = best_cmap(font), best_cmap(office)
    first: dict[str, int] = {}
    for code in sorted(office_cmap):
        if code in cmap:
            first.setdefault(office_cmap[code], code)
    moved = {}
    for code, name in office_cmap.items():
        lowest = first.get(name, code)
        if lowest != code and cmap.get(code) != cmap[lowest]:
            moved[code] = cmap[lowest]
    unicode = [subtable for subtable in table(font, "cmap").tables if subtable.isUnicode()]
    wide = {id(subtable) for subtable in unicode if subtable.format in (12, 13)}
    if not wide:
        moved = {code: name for code, name in moved.items() if code <= 0xFFFF}
    for subtable in unicode:
        subtable.cmap.update(
            {code: name for code, name in moved.items() if id(subtable) in wide or code <= 0xFFFF}
        )
    return len(moved)


def kern_pairs(font: TTFont, office: TTFont) -> dict[tuple[str, str], int]:
    """The Office font's `kern` table pairs whose two characters the face maps, by the face's
    glyphs."""
    cmap = best_cmap(font)
    by_glyph: dict[str, int] = {}
    for code, name in best_cmap(office).items():
        by_glyph.setdefault(name, code)
    pairs = {}
    for subtable in table(office, "kern").kernTables if "kern" in office else ():
        for (left, right), value in subtable.kernTable.items():
            a, b = by_glyph.get(left), by_glyph.get(right)
            if a in cmap and b in cmap:
                pairs[(cmap[a], cmap[b])] = value
    return pairs


def set_kern_table(font: TTFont, pairs: dict[tuple[str, str], int]) -> None:
    kern: Any = newTable("kern")
    kern.version = 0
    subtable = KernTable_format_0()
    subtable.version, subtable.coverage, subtable.format = 0, 1, 0
    subtable.kernTable = dict(pairs)
    kern.kernTables = [subtable]
    font["kern"] = kern


def empty_gpos() -> Any:  # noqa: ANN401 - a fontTools table
    """An empty `GPOS` table with a `DFLT` default language system."""
    lang: Any = ot_table("LangSys")
    lang.LookupOrder, lang.ReqFeatureIndex, lang.FeatureIndex, lang.FeatureCount = (
        None,
        0xFFFF,
        [],
        0,
    )
    script: Any = ot_table("Script")
    script.DefaultLangSys, script.LangSysRecord, script.LangSysCount = lang, [], 0
    record: Any = ot_table("ScriptRecord")
    record.ScriptTag, record.Script = "DFLT", script
    gpos: Any = ot_table("GPOS")
    gpos.Version = 0x00010000
    gpos.ScriptList = ot_table("ScriptList")
    gpos.ScriptList.ScriptRecord, gpos.ScriptList.ScriptCount = [record], 1
    gpos.FeatureList = ot_table("FeatureList")
    gpos.FeatureList.FeatureRecord, gpos.FeatureList.FeatureCount = [], 0
    gpos.LookupList = ot_table("LookupList")
    gpos.LookupList.Lookup, gpos.LookupList.LookupCount = [], 0
    wrapped: Any = newTable("GPOS")
    wrapped.table = gpos
    return wrapped


def set_kerning(font: TTFont, office: TTFont, base: Base) -> int:
    """The Office font's kern table pairs by character as a kern table, and as the GPOS kern
    feature, or for a base with `gpos_kerning` the Office font's own GPOS pair lookups, or for a
    base with `own_layout` its own `GPOS`, or no `GPOS` when the Office font has none; returns the
    count of the kern table's pairs."""
    pairs = kern_pairs(font, office)
    if "kern" in office:
        set_kern_table(font, pairs)
    elif "kern" in font:
        del font["kern"]
    if base.own_layout:
        return len(pairs)
    if "GPOS" in font:
        del font["GPOS"]
    if "GPOS" not in office:
        return len(pairs)
    if base.gpos_kerning:
        font["GPOS"] = gpos_kerning(font, office)
        return len(pairs)
    if not pairs:
        font["GPOS"] = empty_gpos()
        return 0
    rules = "\n".join(f"  pos \\{a} \\{b} {v};" for (a, b), v in sorted(pairs.items()))
    addOpenTypeFeaturesFromString(
        font,
        "languagesystem DFLT dflt;\nlanguagesystem latn dflt;\n"
        f"feature kern {{\n{rules}\n}} kern;\n",
        tables=["GPOS"],
    )
    return len(pairs)


def counterparts(font: TTFont, office: TTFont) -> dict[str, list[str]]:
    """For each Office glyph, the face's glyphs that stand for it: a face glyph stands for the
    Office glyph of its lowest character that both map."""
    office_cmap = best_cmap(office)
    chosen: dict[str, str] = {}
    for code, name in sorted(best_cmap(font).items()):
        if code in office_cmap:
            chosen.setdefault(name, office_cmap[code])
    found: dict[str, list[str]] = {}
    for name, office_name in chosen.items():
        found.setdefault(office_name, []).append(name)
    return found


class Translation:
    """The face's glyphs of the Office font's glyphs, in the face's glyph order."""

    def __init__(self, font: TTFont, office: TTFont) -> None:
        self.order = font.getReverseGlyphMap()
        self.to = counterparts(font, office)

    def glyphs(self, names: Iterable[str]) -> list[str]:
        return sorted(
            {glyph for name in names for glyph in self.to.get(name, ())}, key=self.order.__getitem__
        )

    def classes(self, definition: Any) -> None:  # noqa: ANN401
        definition.classDefs = {
            glyph: number
            for name, number in definition.classDefs.items()
            for glyph in self.to.get(name, ())
        }

    def pair_set(self, pairs: Any) -> Any:  # noqa: ANN401
        """A copy of the pair set `pairs` with each second glyph replaced by the face's."""
        records = []
        for record in pairs.PairValueRecord:
            for glyph in self.to.get(record.SecondGlyph, ()):
                new = copy.copy(record)
                new.SecondGlyph = glyph
                records.append(new)
        found: Any = ot_table("PairSet")
        found.PairValueRecord = sorted(records, key=lambda new: self.order[new.SecondGlyph])
        found.PairValueCount = len(records)
        return found

    def pairs(self, subtable: Any) -> bool:  # noqa: ANN401
        """The pair positioning `subtable` with the face's glyphs; whether any first glyph stays."""
        if subtable.Format == 1:
            sets = {
                glyph: self.pair_set(pairs)
                for name, pairs in zip(subtable.Coverage.glyphs, subtable.PairSet, strict=True)
                for glyph in self.to.get(name, ())
            }
            firsts = sorted(
                (glyph for glyph, kept in sets.items() if kept.PairValueCount),
                key=self.order.__getitem__,
            )
            subtable.Coverage.glyphs = firsts
            subtable.PairSet = [sets[glyph] for glyph in firsts]
            subtable.PairSetCount = len(firsts)
        else:
            subtable.Coverage.glyphs = self.glyphs(subtable.Coverage.glyphs)
            self.classes(subtable.ClassDef1)
            self.classes(subtable.ClassDef2)
        return bool(subtable.Coverage.glyphs)


def is_pairs(lookup: Any) -> bool:  # noqa: ANN401
    if lookup.LookupType == EXTENSION:
        return all(subtable.ExtensionLookupType == PAIR for subtable in lookup.SubTable)
    return lookup.LookupType == PAIR


def kept_lookup(lookup: Any, translation: Translation) -> Any:  # noqa: ANN401
    """A copy of the pair lookup `lookup` with the face's glyphs, without the subtables that keep
    no glyph, or None when none keeps one."""
    lookup = copy.deepcopy(lookup)
    lookup.SubTable = [
        subtable
        for subtable in lookup.SubTable
        if translation.pairs(getattr(subtable, "ExtSubTable", subtable))
    ]
    lookup.SubTableCount = len(lookup.SubTable)
    return lookup if lookup.SubTable else None


def kern_lookups(gpos: Any, translation: Translation) -> dict[int, Any]:  # noqa: ANN401
    """The Office font's pair lookups of the feature `kern` that keep a glyph, by index, with the
    face's glyphs."""
    used = sorted(
        {
            index
            for record in gpos.FeatureList.FeatureRecord
            if record.FeatureTag == "kern"
            for index in record.Feature.LookupListIndex
        }
    )
    found = {}
    for index in used:
        lookup = gpos.LookupList.Lookup[index]
        if is_pairs(lookup) and (kept := kept_lookup(lookup, translation)) is not None:
            found[index] = kept
    return found


def renumbered(indices: Sequence[int], new: dict[int, int]) -> list[int]:
    return [new[index] for index in indices if index in new]


def gpos_kerning(font: TTFont, office: TTFont) -> Any:  # noqa: ANN401
    """A `GPOS` that holds only the Office font's pair lookups of the feature `kern`, with the
    face's glyphs, in the Office font's scripts and languages."""
    gpos = table(office, "GPOS").table
    lookups = kern_lookups(gpos, Translation(font, office))
    lookup_number = {index: number for number, index in enumerate(lookups)}
    features, feature_number = [], {}
    for index, record in enumerate(gpos.FeatureList.FeatureRecord):
        kept = renumbered(record.Feature.LookupListIndex, lookup_number)
        if record.FeatureTag == "kern" and kept:
            feature_number[index] = len(features)
            features.append(feature_record(kept))
    found: Any = ot_table("GPOS")
    found.Version = 0x00010000
    found.ScriptList = copy.deepcopy(gpos.ScriptList)
    for language in languages(found.ScriptList):
        language.FeatureIndex = renumbered(language.FeatureIndex, feature_number)
        language.FeatureCount = len(language.FeatureIndex)
        language.ReqFeatureIndex = feature_number.get(language.ReqFeatureIndex, 0xFFFF)
    found.FeatureList = ot_table("FeatureList")
    found.FeatureList.FeatureRecord, found.FeatureList.FeatureCount = features, len(features)
    found.LookupList = ot_table("LookupList")
    found.LookupList.Lookup, found.LookupList.LookupCount = list(lookups.values()), len(lookups)
    gpos_table: Any = newTable("GPOS")
    gpos_table.table = found
    return gpos_table


def feature_record(lookups: list[int]) -> Any:  # noqa: ANN401
    record: Any = ot_table("FeatureRecord")
    record.FeatureTag = "kern"
    record.Feature = ot_table("Feature")
    record.Feature.FeatureParams = None
    record.Feature.LookupListIndex, record.Feature.LookupCount = lookups, len(lookups)
    return record


def languages(scripts: Any) -> list[Any]:  # noqa: ANN401
    """Every language system of the script list `scripts`, the default ones included."""
    found = []
    for record in scripts.ScriptRecord:
        if record.Script.DefaultLangSys is not None:
            found.append(record.Script.DefaultLangSys)
        found += [language.LangSys for language in record.Script.LangSysRecord]
    return found


def set_names(font: TTFont, family: str, style: str, postscript: str, full: str) -> None:
    names = table(font, "name")
    for record in list(names.names):
        if record.nameID in (1, 2, 3, 4, 6, 16, 17):
            names.removeNames(nameID=record.nameID)
    for name_id, value in (
        (1, family),
        (2, style),
        (3, f"{postscript};{full}"),
        (4, f"{full} {style}"),
        (6, postscript),
    ):
        set_name(font, name_id, value)


def set_name(font: TTFont, name_id: int, value: str) -> None:
    for platform, encoding, language in NAME_PLATFORMS:
        table(font, "name").setName(value, name_id, platform, encoding, language)


def office_version(office: TTFont) -> str:
    """The version of the Office face `office` as major.minor with two digits, from its version
    string, or else from its `head` revision."""
    match = re.search(r"(\d+)\.(\d+)", table(office, "name").getDebugName(5) or "")
    if match:
        return f"{int(match.group(1))}.{match.group(2)[:2].ljust(2, '0')}"
    return f"{table(office, 'head').fontRevision:.2f}"


def set_version(font: TTFont, version: str, number: int, postscript: str) -> None:
    """The version string `Version VERSION.NUMBER`, the unique name `VERSION.NUMBER;POSTSCRIPT`
    and the `head` revision VERSION."""
    set_name(font, 5, f"Version {version}.{number}")
    set_name(font, 3, f"{version}.{number};{postscript}")
    table(font, "head").fontRevision = float(version)


@dataclass(frozen=True)
class Draft:
    """What the command line asks for."""

    out: str
    base_dir: str
    office_dir: str
    base: Base
    number: int
    release: int | None
    as_office: bool
    fill: bool
    share: bool
    prune: bool = False

    @property
    def full(self) -> str:
        return (
            self.base.family
            if self.release is not None
            else f"{self.base.family} draft {self.number}"
        )

    @property
    def postscript(self) -> str:
        draft = "" if self.release is not None else f"Draft{self.number}"
        return names.plain(self.base.family) + draft


def parsed(argv: Sequence[str]) -> Draft:
    parser = argparse.ArgumentParser(prog="open_draft.py", usage=(__doc__ or "").split(":", 1)[0])
    parser.add_argument("out")
    parser.add_argument("base_dir")
    parser.add_argument("office_dir")
    parser.add_argument("--base", choices=sorted(BASES), default="arimo")
    numbers = parser.add_mutually_exclusive_group()
    numbers.add_argument("--draft", type=int, default=1)
    numbers.add_argument("--release", type=int)
    for flag in ("--as-office", "--fill", "--share", "--prune"):
        parser.add_argument(flag, action="store_true")
    arguments = parser.parse_args(argv)
    if arguments.release is not None and arguments.as_office:
        parser.error("--release takes no --as-office")
    return Draft(
        arguments.out,
        arguments.base_dir,
        arguments.office_dir,
        BASES[arguments.base],
        arguments.draft,
        arguments.release,
        arguments.as_office,
        arguments.fill,
        arguments.share,
        arguments.prune,
    )


def keep_names(font: TTFont) -> None:
    """Stores the face's glyph names as `post` format 2 when it stores none (format 3), so that a
    later step that saves and reads the face again finds its glyphs under the names it gave."""
    post = table(font, "post")
    if post.formatType == 3.0:
        post.formatType = 2.0
        post.extraNames = []
        post.mapping = {}


def add_wide_map(font: TTFont, office: TTFont) -> None:
    """A format 12 subtable (platform 3, encoding 10) of the face's characters when the Office face
    maps a character beyond U+FFFF and the face has no subtable to hold it, as Caladea has none
    for Cambria Math's math letters."""
    cmap = table(font, "cmap")
    if max(best_cmap(office), default=0) <= 0xFFFF or any(
        subtable.isUnicode() and subtable.format in (12, 13) for subtable in cmap.tables
    ):
        return
    subtable: Any = CmapSubtable.newSubtable(12)
    subtable.platformID, subtable.platEncID, subtable.language = 3, 10, 0
    subtable.cmap = dict(best_cmap(font))
    cmap.tables.append(subtable)


def drop_vertical(font: TTFont, office: TTFont) -> None:
    """The face without the vertical metrics tables that the Office face lacks, which the later
    steps would leave short of their added glyphs, and without the layout tables that it lacks."""
    for tag in (*VERTICAL, *LAYOUT):
        if tag in font and tag not in office:
            del font[tag]


def build_face(draft: Draft, style: str, postscript: str, office: TTFont) -> str:
    """The face of `style` written into OUT_DIR; returns its line of the output."""
    stem = style.replace(" ", "")
    font = TTFont(os.path.join(draft.base_dir, draft.base.file.format(stem)))
    unhint(font)
    drop_vertical(font, office)
    if table(font, "head").unitsPerEm != UPEM:
        scale_upem(font, UPEM)
    missing = len(set(best_cmap(office)) - set(best_cmap(font)))
    if draft.prune or (draft.fill and len(font.getGlyphOrder()) + missing > MAX_GLYPHS):
        prune_to_office(font, office, keep_layout=draft.base.own_layout)
    add_wide_map(font, office)
    extra = f"\t{share(font, office)} shared" if draft.share else ""
    advances = set_advances(font, office)
    if draft.fill:
        extra += f"\t{decompose(font)} decomposed\t{fill(font, office)} empty"
    set_vertical(font, office)
    set_face_values(font, office)
    pairs = set_kerning(font, office, draft.base)
    own = f"{draft.postscript}-{stem}"
    family = draft.base.office if draft.as_office else draft.base.family
    set_names(font, family, style, postscript if draft.as_office else own, draft.full)
    if draft.release is not None:
        set_version(font, office_version(office), draft.release, own)
    if draft.as_office:
        set_name(font, 5, table(office, "name").getDebugName(5))
    keep_names(font)
    name = f"{own}.ttf"
    font.save(os.path.join(draft.out, name))
    return f"{name}\t{advances} advances\t{pairs} kerning pairs{extra}"


def main(argv: Sequence[str], write: Callable[[str], None] = print) -> None:
    draft = parsed(argv)
    os.makedirs(draft.out, exist_ok=True)
    offices = office_faces(draft.office_dir, draft.base.office)
    names = OFFICE[draft.base.office].postscript
    for postscript in names:
        if postscript not in offices:
            sys.exit(f"no face {postscript} in {draft.office_dir}")
    for style, postscript in zip(STYLES[: len(names)], names, strict=True):
        write(build_face(draft, style, postscript, TTFont(offices[postscript])))


if __name__ == "__main__":
    main(sys.argv[1:])
