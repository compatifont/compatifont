"""mark_joins.py OUT OFFICE FACE...: gives each face of a draft whose base keeps its own `GSUB` the
joins of letters and marks of the Office face of its family and style in OFFICE (name IDs 1 and
2), observed with HarfBuzz, and writes it into OUT. Characters of the Arabic script stay as the
Arabic steps leave them.

- A ligature of the face's feature `ccmp` stays only where the Office face also draws its
  characters as one glyph. A ligature with a glyph that no character maps stays, as nothing shows
  what the Office face does with it, and a lookup that keeps no ligature leaves the feature.
- A chained lookup of `ccmp` that changes a glyph before marks alone (no glyph behind it, each
  glyph ahead of it a mark) leaves the feature. In the place of the first, one chained lookup
  gives the Office face's substitutions of a letter before marks: for each letter and mark that
  both faces map, where the Office face draws the letter alone with its own glyph and before the
  mark with the glyph of another character that both map, and the mark with its own glyph, the
  face draws the letter with its glyph of that character before that mark; for each such letter
  also each ordered pair of marks where the first mark alone keeps the letter's own glyph. The
  shaper composes and orders the characters before `ccmp`, so a text that the Office face
  composes or reorders gives no substitution.
- Each lookup of the feature `liga` skips marks when the Office face joins one of its ligatures
  with one of `ACROSS` between its first two characters.

The values are read from OFFICE when it runs and written into the faces in the scratch folder
only. Prints per face the counts of the ligatures kept and left out, of the lookups that leave
`ccmp`, of the substitutions written and of the `liga` lookups that skip marks, never a value of
the Office face.

`uv run -q --with fonttools --with uharfbuzz --with freetype-py python3 -I -B mark_joins.py OUT
OFFICE FACE...`
"""

import importlib
import io
import os
import sys
import unicodedata
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any

from fontTools import unicodedata as font_unicodedata
from fontTools.otlLib import builder as otl
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables

# `python3 -I` leaves the script's folder off the path that imports search.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from own_vdmx import names, office_faces

# uharfbuzz is a compiled module without type stubs, and fontTools makes most of its table classes
# when it runs.
hb: Any = importlib.import_module("uharfbuzz")
OT_TABLES: Any = otTables

LIGATURE, CHAINED, EXTENSION = 4, 6, 7
IGNORE_MARKS = 0x8
# The marks put between the first two characters of a ligature, to see whether the Office face
# joins it across a mark: an acute above, a dot below and an equals sign below.
ACROSS = (0x0301, 0x0323, 0x0347)
# The substitutions of a letter before marks: {(letter, other character): contexts}, each context
# the marks after the letter, one or two.
Substitutions = dict[tuple[int, int], set[tuple[int, ...]]]


class Shaper:
    """Shapes code points with one face and names the glyphs that it gives."""

    def __init__(self, font: TTFont) -> None:
        data = io.BytesIO()
        font.save(data)
        self.font = hb.Font(hb.Face(data.getvalue()))
        self.order = font.getGlyphOrder()

    def glyphs(self, text: Sequence[int]) -> list[str]:
        buffer = hb.Buffer()
        buffer.add_codepoints(list(text))
        buffer.guess_segment_properties()
        hb.shape(self.font, buffer, {})
        return [self.order[info.codepoint] for info in buffer.glyph_infos]


@dataclass
class Office:
    """The Office face as a shaper, with its glyph of each character and its lowest character of
    each glyph."""

    shaper: Shaper
    cmap: dict[int, str]
    character: dict[str, int] = field(init=False)

    def __post_init__(self) -> None:
        self.character = {}
        for code, name in sorted(self.cmap.items()):
            self.character.setdefault(name, code)

    def joins(self, text: Sequence[int]) -> bool:
        return len(self.shaper.glyphs(text)) < len(text)

    def other(self, letter: int, marks: Sequence[int]) -> int | None:
        """The character whose glyph the Office face draws for `letter` before `marks`, None
        where it draws the letter's own glyph, a glyph of no character, or the marks otherwise."""
        glyphs = self.shaper.glyphs([letter, *marks])
        if glyphs[1:] != [self.cmap[mark] for mark in marks] or glyphs[0] == self.cmap[letter]:
            return None
        return self.character.get(glyphs[0])


@dataclass
class Counts:
    """What the step changed in one face."""

    kept: int = 0
    left_out: int = 0
    unseen: int = 0
    lookups_out: int = 0
    substitutions: int = 0
    skipping: int = 0


def cmap_of(font: TTFont) -> dict[int, str]:
    """The face's best Unicode character map."""
    return font.getBestCmap() or {}


def arabic(code: int) -> bool:
    return font_unicodedata.script(chr(code)) == "Arab"


def subtables(lookup: Any) -> list[Any]:  # noqa: ANN401 - fontTools does not type its tables
    """The lookup's subtables, those of its extension subtables for an extension lookup."""
    if lookup.LookupType == EXTENSION:
        return [subtable.ExtSubTable for subtable in lookup.SubTable]
    return list(lookup.SubTable)


def lookup_type(lookup: Any) -> int:  # noqa: ANN401
    found: int = subtables(lookup)[0].LookupType if lookup.SubTable else lookup.LookupType
    return found


def feature_lookups(table: Any, tag: str) -> list[int]:  # noqa: ANN401
    """The indices of the lookups of each feature `tag` of the `GSUB` table `table`."""
    return sorted(
        {
            index
            for record in table.FeatureList.FeatureRecord
            if record.FeatureTag == tag
            for index in record.Feature.LookupListIndex
        }
    )


def other_lookups(table: Any, tag: str) -> set[int]:  # noqa: ANN401
    """The indices of the lookups of each feature but `tag`."""
    return {
        index
        for record in table.FeatureList.FeatureRecord
        if record.FeatureTag != tag
        for index in record.Feature.LookupListIndex
    }


def leave_feature(table: Any, tag: str, indices: set[int]) -> None:  # noqa: ANN401
    for record in table.FeatureList.FeatureRecord:
        if record.FeatureTag == tag:
            kept = [index for index in record.Feature.LookupListIndex if index not in indices]
            record.Feature.LookupListIndex = kept
            record.Feature.LookupCount = len(kept)


def characters(glyphs: Iterable[str], character: dict[str, int]) -> list[int] | None:
    """The characters of `glyphs`, None when a glyph has none."""
    found = [character.get(name) for name in glyphs]
    return None if None in found else [code for code in found if code is not None]


def keep_ligatures(subtable: Any, character: dict[str, int], office: Office, counts: Counts) -> int:  # noqa: ANN401
    """Leaves out of the ligature subtable each ligature that the Office face does not join;
    returns how many stay."""
    kept_here = 0
    for first, ligatures in list(subtable.ligatures.items()):
        kept = []
        for ligature in ligatures:
            text = characters([first, *ligature.Component], character)
            if text is None or any(arabic(code) for code in text):
                counts.unseen += 1
                kept.append(ligature)
            elif office.joins(text):
                counts.kept += 1
                kept.append(ligature)
            else:
                counts.left_out += 1
        subtable.ligatures[first] = kept
        if not kept:
            del subtable.ligatures[first]
        kept_here += len(kept)
    return kept_here


def ccmp_ligatures(
    table: Any,  # noqa: ANN401 - fontTools does not type its tables
    character: dict[str, int],
    office: Office,
    counts: Counts,
) -> set[int]:
    """Leaves out the ligatures of `ccmp` that the Office face does not join; returns the lookups
    that keep none."""
    empty = set()
    for index in feature_lookups(table, "ccmp"):
        lookup = table.LookupList.Lookup[index]
        if lookup.SubTable and lookup_type(lookup) == LIGATURE:
            kept = [
                keep_ligatures(subtable, character, office, counts)
                for subtable in subtables(lookup)
            ]
            if not any(kept):
                empty.add(index)
    return empty


def before_marks(lookup: Any, character: dict[str, int]) -> bool:  # noqa: ANN401
    """Whether the chained lookup changes a glyph before marks alone: each glyph ahead of it that
    a character maps is the glyph of a mark, and no glyph that it changes is the glyph of an Arabic
    character."""
    for subtable in subtables(lookup):
        if subtable.Format != 3 or subtable.BacktrackCoverage or not subtable.LookAheadCoverage:
            return False
        ahead = [
            character[name]
            for coverage in subtable.LookAheadCoverage
            for name in coverage.glyphs
            if name in character
        ]
        if not ahead or any(not unicodedata.category(chr(code)).startswith("M") for code in ahead):
            return False
        changed = (name for coverage in subtable.InputCoverage for name in coverage.glyphs)
        if any(arabic(character[name]) for name in changed if name in character):
            return False
    return True


def marks_ahead(table: Any, character: dict[str, int]) -> list[int]:  # noqa: ANN401
    """The chained lookups of `ccmp`, in no other feature, that change a glyph before marks
    alone."""
    elsewhere = other_lookups(table, "ccmp")
    return [
        index
        for index in feature_lookups(table, "ccmp")
        if index not in elsewhere
        and table.LookupList.Lookup[index].SubTable
        and lookup_type(table.LookupList.Lookup[index]) == CHAINED
        and before_marks(table.LookupList.Lookup[index], character)
    ]


def letters_and_marks(font: TTFont, office: Office) -> tuple[list[int], list[int]]:
    """The letters outside Arabic and the marks that both faces map."""
    shared = sorted(set(cmap_of(font)) & set(office.cmap))
    letters = [c for c in shared if unicodedata.category(chr(c)).startswith("L") and not arabic(c)]
    marks = [
        c
        for c in shared
        if unicodedata.category(chr(c)) == "Mn" and font_unicodedata.script(chr(c)) == "Zinh"
    ]
    return letters, marks


def observed(office: Office, letters: Sequence[int], marks: Sequence[int]) -> Substitutions:
    """The Office face's substitutions of a letter before one mark or two."""
    found: Substitutions = {}
    for letter in letters:
        if office.shaper.glyphs([letter]) != [office.cmap[letter]]:
            continue
        alone = set()
        for mark in marks:
            other = office.other(letter, [mark])
            if other is not None:
                found.setdefault((letter, other), set()).add((mark,))
                alone.add(mark)
        if alone:
            observed_pairs(office, letter, [m for m in marks if m not in alone], marks, found)
    return found


def observed_pairs(
    office: Office, letter: int, firsts: Sequence[int], marks: Sequence[int], found: Substitutions
) -> None:
    """The Office face's substitutions of `letter` before each first mark of `firsts`, which alone
    keeps the letter, and each second mark of `marks`."""
    for first in firsts:
        if office.shaper.glyphs([letter, first]) != [office.cmap[letter], office.cmap[first]]:
            continue
        for second in marks:
            other = office.other(letter, [first, second])
            if other is not None:
                found.setdefault((letter, other), set()).add((first, second))


def chained_subtable(
    letter: str, ahead: Sequence[Sequence[str]], single: int, glyph_map: dict[str, int]
) -> Any:  # noqa: ANN401
    """A chained subtable that applies the lookup `single` to `letter` before `ahead`."""
    subtable: Any = OT_TABLES.ChainContextSubst()
    subtable.Format = 3
    subtable.BacktrackCoverage, subtable.BacktrackGlyphCount = [], 0
    subtable.InputCoverage = [otl.buildCoverage([letter], glyph_map)]
    subtable.InputGlyphCount = 1
    subtable.LookAheadCoverage = [otl.buildCoverage(glyphs, glyph_map) for glyphs in ahead]
    subtable.LookAheadGlyphCount = len(ahead)
    record: Any = OT_TABLES.SubstLookupRecord()
    record.SequenceIndex, record.LookupListIndex = 0, single
    subtable.SubstLookupRecord, subtable.SubstCount = [record], 1
    return subtable


def contexts(marks: set[tuple[int, ...]]) -> list[list[list[int]]]:
    """The contexts of one substitution as lookahead lists: the single marks in one list, and the
    pairs of marks grouped by the second marks that follow each first mark."""
    found = []
    singles = sorted(context[0] for context in marks if len(context) == 1)
    if singles:
        found.append([singles])
    seconds: dict[int, set[int]] = {}
    for context in marks:
        if len(context) == 2:
            seconds.setdefault(context[0], set()).add(context[1])
    groups: dict[frozenset[int], list[int]] = {}
    for first, after in sorted(seconds.items()):
        groups.setdefault(frozenset(after), []).append(first)
    found += [[firsts, sorted(after)] for after, firsts in groups.items()]
    return found


def substitution_lookup(font: TTFont, table: Any, found: Substitutions) -> Any:  # noqa: ANN401
    """One chained lookup of the substitutions `found`, each with its single substitution lookup
    added at the end of the lookup list."""
    cmap = cmap_of(font)
    glyph_map = font.getReverseGlyphMap()
    chained = []
    for (letter, other), marks in sorted(found.items()):
        single = otl.buildLookup([otl.buildSingleSubstSubtable({cmap[letter]: cmap[other]})])
        table.LookupList.Lookup.append(single)
        table.LookupList.LookupCount = len(table.LookupList.Lookup)
        for ahead in contexts(marks):
            glyphs = [[cmap[code] for code in group] for group in ahead]
            chained.append(
                chained_subtable(cmap[letter], glyphs, len(table.LookupList.Lookup) - 1, glyph_map)
            )
    return otl.buildLookup(chained)


def skip_marks_in_liga(table: Any, character: dict[str, int], office: Office) -> int:  # noqa: ANN401
    """Sets the flag that skips marks on each lookup of `liga` whose ligature the Office face joins
    across a mark; returns how many lookups take it."""
    mapped = set(character.values())
    across = [mark for mark in ACROSS if mark in office.cmap and mark in mapped]
    count = 0
    for index in feature_lookups(table, "liga"):
        lookup = table.LookupList.Lookup[index]
        if (
            lookup.LookupFlag & IGNORE_MARKS
            or not lookup.SubTable
            or lookup_type(lookup) != LIGATURE
        ):
            continue
        texts = [
            characters([first, *ligature.Component], character)
            for subtable in subtables(lookup)
            for first, ligatures in subtable.ligatures.items()
            for ligature in ligatures
        ]
        if any(
            text is not None
            and office.joins(text)
            and any(office.joins([text[0], mark, *text[1:]]) for mark in across)
            for text in texts
        ):
            lookup.LookupFlag |= IGNORE_MARKS
            count += 1
    return count


def join_as_office(font: TTFont, office: Office) -> Counts:
    """Gives `font` the Office face's joins of letters and marks."""
    counts = Counts()
    table = font["GSUB"].table
    character = {name: code for code, name in sorted(cmap_of(font).items(), reverse=True)}
    leave_feature(table, "ccmp", ccmp_ligatures(table, character, office, counts))
    places = marks_ahead(table, character)
    found = observed(office, *letters_and_marks(font, office))
    counts.substitutions = sum(len(marks) for marks in found.values())
    if found and not places:
        raise SystemExit(
            "no chained lookup of ccmp gives a place to the substitutions of a letter before marks"
        )
    if found:
        table.LookupList.Lookup[places[0]] = substitution_lookup(font, table, found)
    leave_feature(table, "ccmp", set(places[1:] if found else places))
    counts.lookups_out = len(places) - (1 if found else 0)
    counts.skipping = skip_marks_in_liga(table, character, office)
    return counts


def main() -> None:
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    out, office_folder, paths = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(out, exist_ok=True)
    office_of = office_faces(office_folder)
    for path in paths:
        font = TTFont(path)
        theirs = office_of.get(names(font))
        if theirs is None:
            sys.exit(f"{os.path.basename(path)}: no Office face of its family and style")
        office_font = TTFont(theirs.path)
        office = Office(Shaper(office_font), cmap_of(office_font))
        counts = join_as_office(font, office) if "GSUB" in font else Counts()
        font.save(os.path.join(out, os.path.basename(path)))
        print(
            f"{os.path.basename(path)}: ccmp ligatures kept {counts.kept}, left out "
            f"{counts.left_out}, not seen {counts.unseen}; {counts.lookups_out} lookups of a "
            f"letter before marks leave ccmp; {counts.substitutions} contexts of the Office "
            f"face's substitutions of a letter before marks; {counts.skipping} liga lookups "
            "skip marks",
            flush=True,
        )


if __name__ == "__main__":
    main()
