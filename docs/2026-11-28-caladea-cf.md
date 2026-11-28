# Caladea CF

The open font in the place of Cambria, built like Celeborn CF: each glyph an outline of an open
base, at Cambria's advances, kerning and line values. The watch asked for it on 2026-11-28, since
Cambria is the font of the most documents that no open font yet replaces.

## Bases

| Part | Base | License | Reserved font names |
| --- | --- | --- | --- |
| Latin, digits, punctuation | Caladea, the first fonts of huertatipografica/Caladea (commit c45d50451d) | SIL Open Font License 1.1 | none |
| Further Latin, Cyrillic and Greek | Noto Serif (notofonts/latin-greek-cyrillic), at one factor per style | SIL Open Font License 1.1 | none |

Caladea reserves no name, so the font is named Caladea CF by the rule of the other fonts.

Caladea was drawn with Cambria's advances, but the published Caladea of Google Fonts, the last
commit of its repository, is not: its spacing changed in 2019 ("tracking and kerning
adjustments"). Against the target's Cambria Regular, 247 of the 434 characters that both map
differ by more than 20 units of 2048 (the digit one by 393). Two releases keep Cambria's advances,
389 of the 416 shared characters within the rounding of 1000 units per em to 2048, and the rest
symbols and arrows:

- the first fonts of the repository, OFL, with CFF outlines;
- the Chrome OS fonts of 2013, with TrueType outlines, under the Apache License 2.0.

Caladea CF takes the first, so that every base is under the OFL and the font stays one OFL font.
The watch has the choice for the owner (2026-11-28); the second would change only the base and the
license.

## Base faces at 2048 units per em

The base has 1000 units per em and CFF outlines, the other bases 2048 and TrueType. A new step 0
of the build (`tools/build/base_faces.py`) writes each base face at 2048 units per em, every
coordinate and value times 2.048, which keeps each outline's shape and its size in the em, with
each cubic curve as quadratic curves within one unit of 2048. Against the scaled CFF outlines, the
glyphs' boxes differ by at most 0.83 units of 2048 (one glyph of the Italic; every other glyph by
less than half a unit), and every advance is the same. The conversion also sets each left side
bearing to the outline's left edge: Caladea's `hmtx` holds side bearings up to 2 units of 1000 off
its CFF outlines, which a CFF renderer ignores and a TrueType renderer would follow.

## Characters that Caladea lacks

The target's Cambria maps more characters than Caladea in each face, its Regular, which shares its
collection with Cambria Math, the most. Noto Serif gives the Latin, Cyrillic and Greek that it
has, at one factor per style, the median over the characters that it gives of Cambria's ink height
over Noto Serif's (`tools/borrowed_scale.py`):

| Style | Characters from Noto Serif | Factor | Quartiles |
| --- | ---: | ---: | --- |
| Regular | 1,817 | 0.929 | 0.895 to 0.952 |
| Bold | 1,744 | 0.931 | 0.905 to 0.950 |
| Italic | 1,743 | 0.928 | 0.892 to 0.949 |
| Bold Italic | 1,743 | 0.931 | 0.904 to 0.952 |

The other characters stay unmapped, so that a program takes them from another font. In the
Regular, most of them are mathematical symbols and letters (Noto Sans Math has 2,175 of them).

## Prediction of the check of the first draft against Cambria

Written before the check, from Celeborn CF's check against Calibri and the checks of Caladea
against the same Cambria files in `examples/caladea/`. The check runs twice, against the Regular
and against the other three faces, since they are two versions.

| Item | Predicted result | Rejected when |
| --- | --- | --- |
| `hmtx.advanceWidth` | equal | any shared character's advance differs |
| the line values of `hhea` and `OS/2`, and the other `OS/2` and `post` values that `open_draft.py` takes | equal, but `post.italicAngle` of the italic faces, which keeps Caladea's | another value differs |
| `gasp` | equal | differs |
| `hdmx`, `LTSH`, `VDMX`, `MATH`, `vhea`, `vmtx`, `VORG` | absent | either face has one |
| `kern`, `GPOS.kern` | differs, in under 1 % of the compared pairs | equal, or 1 % or more differ |
| `cmap` | subset: the Regular misses more than 2,000 characters, each other face fewer than 600 | another result or count |
| `glyf` boxes, `GSUB`, `GPOS` | differs | equal |

The level of the whole font is then "widths", as for Arimo CF.

## Result of the first draft

Both checks give the level "widths". Every predicted item holds but one: `kern` differs in 356 of
30,249 pairs against the Regular (1.18 %) and in 1,198 of 105,701 against the other three faces
(1.13 %), not in under 1 %. The bound was wrong when it was written: Celeborn CF's own check
counts 1.09 %. `GPOS.kern` differs in 230 of 639,441 pairs (0.04 %) and in 6,297 of 1,884,871
(0.33 %).

Every differing `kern` pair holds a character that Cambria draws with the glyph of another
character and the draft with a glyph of its own: the hyphens U+2010 and U+2011, which Cambria
draws with its hyphen-minus, in every face, and in the other three faces also U+000D and the
no-break space, which Cambria draws with its space. Caladea lacks these characters, so the first
step gave each an empty glyph and Noto Serif filled it, without the hyphen's or the space's
kerning pairs. The first step's sharing rule now maps such a character to the base's glyph of the
lowest character that shares its Office glyph and that the base maps, also when the base lacks
it.

## Prediction of the check of the second draft

Written before the second draft is built, for both checks:

| Item | Predicted result | Rejected when |
| --- | --- | --- |
| `kern` | equal | any pair differs |
| `GPOS.kern` | differs, in fewer pairs than the first draft (230 and 6,297) | equal, or as many pairs or more differ |
| every other item, and `cmap`'s missing counts (2,420 and 482) | as in the first draft | another result or count |

## Result of the second draft

Both checks give the level "widths". `kern` is equal in every pair, as predicted, and every other
item and the missing counts are as in the first draft. The `GPOS.kern` prediction fails: it still
differs in 230 and 6,297 pairs. These are the pairs whose shaped kerning differs from Cambria's
before step 4 (`office_values.py`), 230 in the Regular and 1,929, 2,184 and 2,184 in the other
three faces, which step 4 corrects with pair lookups of its own, so that no shaped kerning pair
differs after it. `GPOS.kern` compares the values of the lookups, not the shaped kerning, so it
counts the corrected pairs.

The second draft borrows 1,794, 1,725, 1,724 and 1,724 glyphs from Noto Serif. The characters
that it leaves unmapped, 2,420 of the Regular and 160 or 161 of each other face, are listed with
their reasons in its description: Armenian, the Coptic letters of the Greek block, combining marks
for symbols, and symbols, most of them mathematical, that neither base maps.

## Gaps filled from more open fonts

The watch gave lane C the gaps of the open fonts outside Arabic on 2026-11-28, from the owner:
best effort from OFL bases, with one uniform factor per borrowed font and style. Caladea CF's gaps
were Armenian in every face, and in the Regular the mathematical symbols and letters that Cambria
shares with Cambria Math. `tools/coverage_gap.py` against the faces of the second draft, with the
open fonts that compatifont already carries, found a font for nearly every one:

| Borrowed font | Gives | Faces |
| --- | --- | --- |
| Tinos | the Coptic of the Greek block, box drawing, geometric shapes | its four faces |
| STIX Two Math | the mathematical symbols and letters; in the other faces the circled numbers | its one face, in every style |
| Noto Serif Armenian | Armenian | Regular and Bold, slanted in the italics |
| Noto Sans Math, Noto Sans Symbols 2 | a few signs of the Regular | their one face |
| Gelasio | the baht sign | its four faces |
| Noto Sans Mono | a block element, and the reversed C in the italics | Regular and Bold, slanted in the italics |

Cambria's italics slant their Armenian, and Noto Serif Armenian has upright faces only. The owner
allowed on 2026-11-28 that the italic faces take such borrowed letters slanted by the font's one
angle ("ok yes", relayed by the watch). Caladea's italics are drawn as italics, so the angle is
Cambria's own, as for Comic Relief CF and Sindar CF: `tools/slant_angle.py` fits Cambria's Regular
slanted to its Italic best at 9.5 degrees, over all their characters and over the Armenian alone.
The build slants the borrowed upright faces with `base_faces.py --slant`, the step that slants a
base without italics.

The factors, each the median of Cambria's ink height over the font's (`tools/borrowed_scale.py`,
the fonts in the order of the recipe), have narrow quartiles for STIX Two Math in the Regular (1.002,
0.907 to 1.020) and Noto Serif Armenian (0.928 in every face). STIX Two Math's factor in the other
faces, 1.461, comes from the circled numbers alone, which Cambria draws larger than STIX Two Math.
Gelasio and Noto Sans Mono give one or two characters a face, too few for a median; their factors
are the medians over every character that Cambria and the font both map (`--shared`).

The 4 tortoise shell brackets (U+3014 to U+3017) of the Regular stay unmapped: no open font that
compatifont carries maps them, and the fonts that do are CJK fonts of many megabytes.

## Prediction of the third draft and its check

Written before the third draft is built:

| Item | Predicted result | Rejected when |
| --- | --- | --- |
| `cmap` against the Regular | subset, missing 5: the four tortoise shell brackets and U+FE00 | another count |
| `cmap` against the other three faces | equal | any character missing |
| `hmtx.advanceWidth`, `kern`, the line values and the other values | as in the second draft | another result |
| the level of each check | "widths" | another level |
| `outline_check.py` | every glyph passes, the borrowed glyphs against their fonts' faces after step 0 or 2a | any glyph fails |
| the sheets | the Armenian at Cambria's size, slanted in the italics; the math signs at the size of the Latin | a glyph visibly off its Office glyph's box or slant |

## Result of the third draft

The third draft was built on 2026-11-28 with the device data measured by F-Office's `xtask` at
907bf33c6c. The checks against Cambria 6.99 and 6.98 hold the predicted results of every item,
but the sheets show three groups of borrowed glyphs off Cambria's boxes.

- **Held:** `cmap` against the Regular is a subset that misses 5 characters, the four tortoise
  shell brackets and U+FE00, against 2,420 in the second draft. Cambria draws U+FE00 with ink,
  and the fonts that map it here (Noto Serif among them) draw it empty. `cmap` against the other
  three faces is equal, against 482 missing characters in all three before.
- **Held:** every other item keeps the second draft's result. The counts of the items that
  compare glyph by glyph rose with the new characters, from 2,229 to 4,644 places in the Regular
  and from 6,481 to 6,963 in the other three faces, and the new scripts Armenian and Coptic join
  the items: Armenian is equal in `GSUB`, `GPOS` and `GPOS.kern`; Coptic differs in `GPOS`, and in the
  other three faces in `GSUB` too.
- **Held:** both checks reach the level "widths".
- **Held:** the outline check passes in all four faces: each glyph from Caladea and Noto Serif
  as before, each glyph of Tinos, STIX Two Math, Noto Sans Math, Noto Sans Symbols 2 and Gelasio
  at its font's factor, and each glyph of Noto Serif Armenian and Noto Sans Mono against their
  faces of step 2a, slanted by 9.5 degrees in the italics.
- **Held:** the Armenian stands at Cambria's size, slanted in the italics as Cambria's: of its 94
  glyphs in each face, 53 to 64 lie within 100 units of Cambria's ink box on every side, and 4 to
  6 more than 300 units off, the abbreviation mark (U+055F), the two eternity signs (U+058D,
  U+058E) and the small letter eh (U+0567), which Noto Serif Armenian draws in other proportions.
- **Failed:** three groups stand visibly off Cambria's box.
  - The box drawing from Tinos: Cambria's vertical line spans the whole line, −455 to 2,075
    units, and its horizontal line lies at 743 to 878; Tinos's at its factor spans −628 to 1,885
    and lies at 555 to 702. In text set solid, a frame drawn with these characters leaves a gap
    of 190 units at the top of each line.
  - The circled numbers of the Regular from STIX Two Math: the factor of the Regular, 1.002,
    fits the 995 math letters, and Cambria draws the 43 circled numbers 1.46 times as tall. In the
    other three faces the circled numbers are the font's only glyphs, and the factor 1.461 fits
    them.
  - Signs from STIX Two Math in the Regular whose size Cambria draws otherwise: of 2,255 glyphs,
    921 lie within 100 units of Cambria's box on every side and 496 more than 300 units off,
    most among the technical signs (90 of 204, with the parts of the tall brackets, which Cambria
    draws 4,732 units high and STIX Two Math 2,610), the operators (135 of 495), the geometric
    shapes (59 of 80) and the arrows (95 of 240). The math letters fit: 24 of 995 lie more than
    300 units off.

A borrowed font takes one factor per style and moves only sideways, so these groups can only
come closer from other fonts in the recipe's order. Each glyph keeps Cambria's advance, so text
breaks its lines as with Cambria.
