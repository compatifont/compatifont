# Intos Display CF

The open font in the place of Aptos Display, built like Intos CF: each glyph an outline of an open
base, at Aptos Display's advances, kerning and line values. The owner approved it as the font after
Intos CF (2026-11-28, through the watch). F-Office's open fonts plan counts Aptos Display in 44
documents, and Word draws it for the major font of the default template, such as the Title style.

## Bases

| Part | Base | License | Reserved font names |
| --- | --- | --- | --- |
| Latin, Greek, Cyrillic, digits, punctuation | Intos Display (muglug/intos, `bases/intos-display-fef9315c14`), Intos with the change from Aptos to Aptos Display applied by its maker | SIL Open Font License 1.1 | none |

Intos Display is in the same commit of Intos as Intos CF's base, and its maker states the same
claim for the family: text set in Aptos keeps its line breaks and pages
(`examples/intos-display/compatifont.toml`, basis `maker`). The characters that it lacks come from
the borrowed fonts of Intos CF, each at one factor for the font and style, measured again against
Aptos Display.

## Three faces

The target's Aptos Display has three faces: Regular, Bold and Italic. It has no Bold Italic, so
for bold italic text a program draws the Bold face with a slant of its own, at the Bold face's
advances. Intos Display CF has the same three faces and no Bold Italic, so that a program does the
same with it, and Intos Display's own Bold Italic is not used. The build takes a recipe's `styles`
for this, as `fonts.py` already does for a font of kind `merge`.

## The check of Intos Display against Aptos Display

`compatifont check` of Intos Display's Regular, Bold and Italic against the target's Aptos Display
faces (word-win), written to `examples/intos-display/checks/`. The prediction, written before the
check runs:

- **P1.** The level is `widths`: every advance of the three faces is Aptos Display's.
- **P2.** These items are `equal` as well: the kerning of `GPOS`, the `hhea` ascender, descender
  and line gap, the typographic and Windows ascent, descent and line gap of `OS/2`, its x-height
  and cap height, and the underline position and thickness of `post`.
- **P3.** `cmap` is a subset: Intos Display lacks the same 99 characters of Aptos Display in each
  face that Intos lacks of Aptos, 297 in all.
- **P4.** `hdmx`, `VDMX` and `LTSH` are `absent`; `kern` differs, as Aptos Display has a `kern`
  table and Intos Display has none.
- **P5.** `GSUB` and `GPOS` differ, so the level is not `layout`.

Every other item is recorded as the check finds it.

The check (2026-11-28, `examples/intos-display/checks/`):

- **P1 holds.** The level is `widths`: every advance of the three faces is Aptos Display's.
- **P2 holds.** The kerning of `GPOS`, the `hhea`, typographic and Windows line values, the
  x-height and cap height, the underline, the strikeout, the subscript and superscript values,
  the weight, width and selection classes and the italic angle are all equal.
- **P3 holds.** `cmap` is a subset: Intos Display lacks 99 of Aptos Display's characters in each
  face, 297 in all, the same characters that Intos lacks of Aptos.
- **P4 holds.** `hdmx`, `VDMX` and `LTSH` are `absent`, and `kern` differs.
- **P5 holds.** `GSUB` and `GPOS` differ.

Recorded: the glyph boxes, `gasp`, `OS/2` average width, PANOSE and code page ranges differ, and
Intos Display has `vhea` and `vmtx` tables that Aptos Display lacks, as for Intos against Aptos.

## Draft 1

What the build does (`fonts/intos-display-cf/recipe.toml`), as for Intos CF:

1. Intos Display's outlines in Regular, Bold and Italic at Aptos Display's advances, with Aptos
   Display's `kern` table pairs and its `hhea`, `OS/2`, `post` and `head` values, Intos Display's
   own `GSUB` and `GPOS`, and Intos Display CF's own names; the vertical tables go.
2. The 78 characters that Intos Display lacks and an open font draws, from the borrowed fonts of
   Intos CF, each at its font's one factor for the style, measured against Aptos Display
   (`borrowed_scale.py`): Noto Sans 0.897, 0.877 and 0.902 (Regular, Bold, Italic), Noto Sans
   Symbols 0.819, Noto Sans Symbols 2 0.912 and Noto Sans Math 0.897 in every style, and Mirza
   0.829, 0.844 and 0.829.
3. The 21 characters that no base draws stay unmapped, with their reasons in the description, the
   same as Intos CF's.
4. Device data measured on the draft by the layout engine; no `hdmx`, `VDMX` or `LTSH`.

The build takes the three faces from the recipe's `styles`. Intos Display has its own base folder,
`bases/intos-display-fef9315c14`, as `own_outlines.py` finds a base face by its style.

No separate prediction of draft 1 was written before its build; the plan above stood as one,
with Intos CF's draft 1 as the expected result. The results (2026-11-28,
`fonts/intos-display-cf/checks/`):

- The level is `widths`, and the `kern` table, `gasp` and every `hhea`, `OS/2` and `post` value
  that the check compares are equal. `cmap` is a subset: the 21 characters of item 3 in each
  face.
- `GPOS.kern` differs in 8 of 1.2 million pairs: in each face, Aptos Display kerns f before the
  ligature characters U+FB01 and U+FB02 (by 3 to 25 units), which Intos Display's lookups do not
  cover, and in two faces the borrowed U+051C before the soft hyphen, as in Intos CF.
- `GSUB` and `GPOS` differ in 53,551 and 54,285 of 1.5 million shaping samples, of the same kinds
  as Intos CF's: every differing Latin and Cyrillic sample carries combining marks (51,142 of the
  53,374 Latin ones two or more), and 165 of the 186 Greek ones are marks on the borrowed yot
  (U+03F3).
- `outline_check.py` passes every glyph of the three faces: 2,823 from Intos Display (2,824 in
  the Italic) moved by one x, 79 borrowed glyphs at their fonts' factors moved by one x, and 41
  (40) empty glyphs.
- The Bold borrowed sheet and the cover show each borrowed glyph as its character, in its style
  and at Aptos Display's height.

## Gaps filled from more open fonts

The watch gave lane C the gaps of the open fonts outside Arabic on 2026-11-28, from the owner:
best effort from OFL bases, with one uniform factor per borrowed font and style. The 21
characters of each face that no base of draft 1 draws come from six more fonts, after the fonts
of draft 1 in the recipe's order:

| Borrowed font | Gives | Factor by style |
| --- | --- | --- |
| Arimo | the 14 Coptic letters of the Greek block (U+03E2 to U+03EF) and the box-drawing line U+2502 | 0.946 and 0.937 (Bold), over the 15 |
| Noto Sans Armenian | the dram sign U+058F | 0.888 to 0.901, over 5 shared characters |
| Noto Sans Bengali | the rupee signs U+09F2 and U+09F3 | 0.991 to 0.992, over 14 |
| Noto Sans Gujarati | the rupee sign U+0AF1 | 0.935 to 0.937, over 5 |
| Noto Sans Tamil | the rupee sign U+0BF9 | 0.888 to 0.897, over 60 |
| Noto Sans Khmer | the riel sign U+17DB | 0.916 to 0.954, over 24 |

`tools/borrowed_scale.py` measures each factor; the Noto Sans fonts give one or two characters, so
their factors are medians over every character that Aptos Display and the font both map
(`--shared`). The five Noto Sans fonts have upright faces only, so the italics take their glyphs
slanted by the recipe's `slant` of 12 degrees, by the owner's extension of the slant exception
(2026-11-28, "ok yes"): `tools/slant_angle.py` fits Aptos Display's Regular to its Italic at 11.5
to 12 degrees, and Aptos Display declares 12.

## Prediction of draft 2

Written before draft 2 is built:

| Item | Predicted result | Rejected when |
| --- | --- | --- |
| `cmap` against Aptos Display | equal in each face, against 63 missing characters (3 times 21) | any character missing |
| the description's `not_covered` | empty, so it goes | a character left |
| every other item | draft 1's result; the counts of the items that compare glyph by glyph or character by character grow with the new characters | another result |
| the level | "widths" | another level |
| `outline_check.py` | every glyph passes, the Noto Sans fonts' glyphs against their slanted faces of step 2a in the italics | any glyph fails |
| the borrowed sheets | the Coptic and the currency signs within about 150 units of Aptos Display's ink box on every side; the box-drawing line U+2502 stops about 300 units below the top of Aptos Display's, which spans the whole line, as Arimo's line at its factor spans −587 to 1,763 units against −553 to 2,068 | a Coptic letter or currency sign visibly off Aptos Display's box, or a line that reaches Aptos Display's top |

## Result of draft 2

Draft 2 is built from the recipe above, with device data that F-Office's `xtask` at 907bf33c6c
measured. Every row of the prediction held but the sheets, where 8 to 10 of the 21 new glyphs of
each face stand more than 150 units off Aptos Display's ink box.

- `compatifont check` against Aptos Display: `cmap` equal in each face, against 63 missing
  characters in draft 1, so the description's `not_covered` list is empty and gone. The new scripts
  (Armenian, Bengali, Coptic, Gujarati, Khmer and Tamil) are equal in `GSUB` and `GPOS`; every
  other item keeps its result, with 1,550,211 shaping samples and 3,258 glyphs compared where draft
  1 compared 1,548,141 and 3,195. The level stays "widths".
- `outline_check.py` passes every glyph of the three faces: the glyphs of Intos Display and of
  draft 1's borrowed fonts as before, the 15 from Arimo at its factor, and the 6 currency signs
  from the faces of step 2a, slanted by 12 degrees in the italics.
- The sheets of the 21 new glyphs (within 150 units on every side: 11 of 21 in the Regular, 12 in
  the Bold and 13 in the Italic) show each glyph as its character, in its face's weight and slant.
  The vertical box-drawing line stops 305 units (321 in the Bold) below the top of Aptos Display's,
  which spans the whole line, as predicted. The other glyphs beyond 150 units differ from Aptos
  Display's in design, which one factor per font cannot change: the small Coptic letters U+03E5,
  U+03E7, U+03E9, U+03EB and U+03EF, which Aptos Display draws with longer descenders or ascenders
  than Arimo, by up to 432 units; the Bengali rupee sign U+09F3, whose top is 254 to 331 units
  higher; the Tamil rupee sign U+0BF9, which Noto Sans Tamil draws 290 to 416 units wider; the riel
  sign U+17DB, whose top is 194 to 229 units lower; in some faces the Gujarati rupee sign U+0AF1,
  by up to 253 units; and a few glyphs by 151 to 179 units in one or two faces. Each glyph keeps
  Aptos Display's advance, so lines break as with Aptos Display.

The mark places of stacked marks, where `GSUB` and `GPOS` still differ for Latin, Greek and
Cyrillic, are the next step.

## Joins of letters and marks

Draft 2's `GSUB` and `GPOS` differ from Aptos Display's in 53,551 and 54,285 of 1,550,211 shaping
samples over the three faces, all in Latin, Greek and Cyrillic. Intos Display keeps its own `GSUB`
with the same three parts as Intos, which join letters and marks otherwise than Aptos Display: the
ligatures of `ccmp`, the substitution of 12 letters before 125 marks and a `liga` that does not
skip marks (`docs/2026-11-28-intos-cf.md`, "Joins of letters and marks"). With `joins = "office"`
in the recipe, `tools/build/mark_joins.py` takes Aptos Display's joins instead, before the values
of step 9. Run on draft 2's Regular, with Aptos Display's family name so that it finds its Office
face, it keeps 242 ligatures of `ccmp`, leaves out 110 and leaves 232 alone that hold a mark that
Aptos Display does not map; it writes 131 contexts of substitutions, of i and j, and one lookup of
`liga` takes the flag.

## Prediction of draft 3

Written before draft 3 is built, from the recipe with `joins = "office"` and draft 2's device data,
which the step does not change, as it runs after the device steps:

| Item | Predicted result | Rejected when |
| --- | --- | --- |
| `GSUB` against Aptos Display | differs in at most 400 samples over the three faces, against 53,551; Greek equal | more than 400, or Greek differs |
| `GPOS` against Aptos Display | differs in at most 6,000 samples, against 54,285 | more than 6,000 |
| the samples compared | fewer than draft 2's 1,550,211, as the ligatures that the step leaves out give no samples | as many or more |
| every other item | draft 2's result and counts | another result or count |
| the level | "widths" | another level |
| the outlines | every glyph's outline and advance as in draft 2, so the sheets do not change | any glyph differs |

## Result of draft 3

Draft 3 is built from the recipe with `joins = "office"`, with draft 2's device data and draft 2's
`SOURCE_DATE_EPOCH`, so that the faces of the device steps are the faces that the data were
measured on. Every row of the prediction held but one: Greek still differs in `GSUB`, in 21
samples.

A first build showed a gap, which the step then closed. Its `GPOS` differed in 1,801 samples, most
of them with a mark on a part of the ligature of two f or of f and i. The new
`tools/build/mark_sheet.py`, which draws texts shaped by HarfBuzz in several faces side by side,
showed why: `liga` now joined f, a grave and f as Aptos Display does, but the grave stood after the
whole ligature, as Intos Display has no places of marks on its ligatures. The step now also takes
the Office face's place of each mark after each part of such a ligature, 120 places in each face,
in a mark-to-ligature lookup of the `GPOS` features `mark` outside Arabic. Intos CF's note shows
the sheet of the same ligatures after the rebuild.

- `compatifont check` against Aptos Display: `GSUB` differs in 21 of 1,473,654 samples, against
  53,551 of 1,550,211 in draft 2, and `GPOS` in 256, against 54,285. Latin and Cyrillic are now
  equal in `GSUB`, and Greek and Cyrillic in `GPOS`. The largest difference of a place falls from
  900 to 794 units. The other 46 items keep draft 2's results, and the level stays "widths".
- Every glyph's outline and advance, the glyph order and `cmap` are those of draft 2 in each face.
  Only `GDEF`, `GPOS`, `GSUB` and `head` change, so the glyph sheets and the cover stay as they
  were.

The samples that still differ are of three kinds, which stay as gaps:

- 21 Greek samples in `GSUB`: the archaic capitals U+0370, U+0372, U+03D8, U+03DA, U+03DE, U+03E0
  and U+03F7 before the tonos U+0384. Aptos Display takes the capital form of the tonos after them,
  and the contextual lookup of Intos Display that does so after the other capitals does not list
  them. Draft 2 had the same samples.
- 186 Latin samples in `GPOS`, of 2 to 41 units: Ɛ, ƴ and ʒ with a mark, before the same letter
  twice. Aptos Display leaves the mark after these letters unattached at the pen, so that it moves
  with the kerning of the letter before the next one. Step 9 attaches the mark where Aptos Display
  draws it after the letter alone, and there it stays when the kerning applies. Draft 2 had them
  too.
- 70 samples in `GPOS`, of up to 794 units: j before U+0485 or U+0486 and a second mark above in
  each face, and i so in the Italic. Intos Display stacks the second mark on the Cyrillic mark, 424
  units higher, with its own mark-to-mark lookup. Aptos Display's Regular and Bold attach it to the
  j as if the Cyrillic mark were not there, and its Italic leaves it at the pen.

## Draft 3 on the current main

Main moved while draft 3 was built: step 1 now also takes the Office face's second code page
range. The record pins the trees of `tools/build` and `bases`, so draft 3 is built again on the
rebased branch, with the same `SOURCE_DATE_EPOCH`. Written before that build:

- P-main. Each face is byte for byte that of draft 3 before the rebase, as the check of draft 3
  finds `OS/2.ulCodePageRange` equal to the Office face's already, so the device data stay; only
  `BUILD.toml`'s trees change. Rejected when any face's SHA-256 changes.

P-main holds: each face has the SHA-256 of draft 3 before the rebase, and only `BUILD.toml`
changed.
