"""merged_face.py OUT FAMILY STYLE VERSION CHARACTERS --font NAME FILE LICENSE...: builds a face
of a font that stands in for other fonts by a map of their characters, from open fonts of one
units per em.

CHARACTERS is a file with one code point per line in the form U+2713, after an optional comment
of lines that start with `#`. Each character takes the glyph of the first `--font` that maps it,
its components decomposed, not scaled and not moved, with that font's advance and left side
bearing; the step exits when a character is in no font, or when a font has other units per em
than the first, since an outline is never scaled. The face holds only these glyphs, after the
first font's `.notdef`, under their fonts' names (with `.N` added where two fonts use one name),
mapped in a `cmap` of format 4 and one of format 12, and no hinting or layout tables. Its line
values, underline and style values come from the first font. Its names are the family FAMILY,
the style STYLE, the PostScript name FAMILY-STYLE without spaces and the version string
"Version VERSION.1", as `own_names.py` names a build; its copyright notice joins, in order and
once each, the first line of each font's LICENSE and the font's own notice.

Writes FAMILY-STYLE.ttf into OUT and FAMILY-STYLE.ttf.added.tsv beside it, one line per glyph in
the columns of `added_glyphs.py` (the glyph's name, its character, the font's name, the font's
glyph, the factor 1.0 and the move 0), which `outline_check.py --borrowed` checks and
`borrowed_sheet.py` draws.

`uv run -q --with fonttools python3 -I -B merged_face.py OUT "Noto Symbols CF" Regular 1.00
characters.txt --font "Noto Sans Symbols 2" FILE LICENSE ...`
"""

import argparse
import os
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import TTFont

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import open_draft
from borrowed_glyphs import scaled, units_per_em

RELEASE = 1
LICENSE = (
    "This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is "
    "available with a FAQ at: https://openfontlicense.org"
)
LICENSE_URL = "https://openfontlicense.org"
VENDOR = "NONE"


@dataclass(frozen=True)
class Source:
    """One open font that gives glyphs: its name in the list, the font and its notice."""

    name: str
    font: TTFont
    notices: tuple[str, ...]


def characters_of(path: str) -> list[int]:
    """The code points of a characters file, in its order."""
    found = []
    with open(path) as file:
        for line in file:
            item = line.strip()
            if not item or item.startswith("#"):
                continue
            if not item.startswith("U+"):
                raise SystemExit(f"{path}: {item!r} is not a code point in the form U+2713")
            found.append(int(item.removeprefix("U+"), 16))
    return found


def source(name: str, path: str, license_path: str) -> Source:
    """The font of `path` with the first line of its license and its own copyright notice."""
    font = TTFont(path)
    with open(license_path) as file:
        first = file.readline().strip()
    own = (open_draft.table(font, "name").getDebugName(0) or "").strip()
    return Source(name, font, tuple(notice for notice in (first, own) if notice))


def free(name: str, taken: set[str]) -> str:
    """`name`, or `name.N` with the lowest N that `taken` does not hold yet."""
    found, number = name, 0
    while found in taken:
        number += 1
        found = f"{name}.{number}"
    return found


@dataclass
class Glyphs:
    """The face's glyphs in order, with their metrics, map and list lines."""

    order: list[str]
    outlines: dict[str, Any]
    metrics: dict[str, tuple[int, int]]
    cmap: dict[int, str]
    lines: list[str]


def gathered(characters: Sequence[int], sources: Sequence[Source]) -> Glyphs:
    """The first font's `.notdef` and each character's glyph from the first font that maps it."""
    first = sources[0].font
    hmtx: Any = first["hmtx"]
    glyphs = Glyphs(
        [".notdef"],
        {".notdef": scaled(first, ".notdef", 1.0)},
        {".notdef": hmtx.metrics[".notdef"]},
        {},
        [],
    )
    maps = [(item, item.font.getBestCmap() or {}) for item in sources]
    for code in characters:
        found = next(((item, cmap[code]) for item, cmap in maps if code in cmap), None)
        if found is None:
            raise SystemExit(f"U+{code:04X}: no font maps it")
        item, their = found
        name = free(their, set(glyphs.order))
        glyphs.order.append(name)
        glyphs.outlines[name] = scaled(item.font, their, 1.0)
        font_hmtx: Any = item.font["hmtx"]
        glyphs.metrics[name] = font_hmtx.metrics[their]
        glyphs.cmap[code] = name
        glyphs.lines.append(f"{name}\t{code:04X}\t{item.name}\t{their}\t1.0\t0")
    return glyphs


def notice(sources: Sequence[Source], glyphs: Glyphs) -> str:
    """The copyright notices of the fonts that give glyphs, once each, in order."""
    used = {line.split("\t")[2] for line in glyphs.lines}
    found: list[str] = []
    for item in sources:
        for text in item.notices if item.name in used else ():
            if text not in found:
                found.append(text)
    return "; ".join(found)


def built(family: str, style: str, version: str, glyphs: Glyphs, sources: Sequence[Source]) -> Any:  # noqa: ANN401 - a fontTools font
    """The face of `glyphs`, with the first font's line, underline and style values."""
    first = sources[0].font
    builder = FontBuilder(units_per_em(first), isTTF=True)
    builder.setupGlyphOrder(glyphs.order)
    builder.setupCharacterMap(glyphs.cmap)
    builder.setupGlyf(glyphs.outlines)
    builder.setupHorizontalMetrics(glyphs.metrics)
    hhea: Any = first["hhea"]
    builder.setupHorizontalHeader(ascent=hhea.ascent, descent=hhea.descent, lineGap=hhea.lineGap)
    postscript = f"{family.replace(' ', '')}-{style.replace(' ', '')}"
    builder.setupNameTable(
        {
            "copyright": notice(sources, glyphs),
            "familyName": family,
            "styleName": style,
            "licenseDescription": LICENSE,
            "licenseInfoURL": LICENSE_URL,
        }
    )
    os2: Any = first["OS/2"]
    builder.setupOS2(
        achVendID=VENDOR,
        usWeightClass=os2.usWeightClass,
        usWidthClass=os2.usWidthClass,
        fsType=0,
        fsSelection=os2.fsSelection & 0x40,
        sTypoAscender=os2.sTypoAscender,
        sTypoDescender=os2.sTypoDescender,
        sTypoLineGap=os2.sTypoLineGap,
        usWinAscent=os2.usWinAscent,
        usWinDescent=os2.usWinDescent,
        sxHeight=os2.sxHeight,
        sCapHeight=os2.sCapHeight,
        panose=os2.panose,
    )
    post: Any = first["post"]
    builder.setupPost(
        underlinePosition=post.underlinePosition, underlineThickness=post.underlineThickness
    )
    font = builder.font
    open_draft.set_names(font, family, style, postscript, family)
    open_draft.set_version(font, version, RELEASE, postscript)
    os2_table: Any = font["OS/2"]
    os2_table.recalcUnicodeRanges(font)
    os2_table.recalcCodePageRanges(font)
    return font


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="merged_face.py")
    for name in ("out", "family", "style", "version", "characters"):
        parser.add_argument(name)
    parser.add_argument(
        "--font", nargs=3, action="append", required=True, metavar=("NAME", "FILE", "LICENSE")
    )
    arguments = parser.parse_args(argv)
    sources = [source(*item) for item in arguments.font]
    em = units_per_em(sources[0].font)
    for item in sources[1:]:
        if units_per_em(item.font) != em:
            raise SystemExit(
                f"{item.name}: {units_per_em(item.font)} units per em, not {em}; an outline is "
                "never scaled"
            )
    glyphs = gathered(characters_of(arguments.characters), sources)
    font = built(arguments.family, arguments.style, arguments.version, glyphs, sources)
    os.makedirs(arguments.out, exist_ok=True)
    stem = f"{arguments.family.replace(' ', '')}-{arguments.style.replace(' ', '')}"
    target = os.path.join(arguments.out, f"{stem}.ttf")
    font.save(target)
    with open(target + ".added.tsv", "w") as file:
        file.write("".join(line + "\n" for line in glyphs.lines))
    print(f"{os.path.basename(target)}: {len(glyphs.lines)} glyphs")


if __name__ == "__main__":
    main()
