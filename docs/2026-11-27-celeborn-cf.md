# Celeborn

The open font in the place of Calibri 6.27, built like Arimo CF and Tinos CF: each glyph an
outline of an open base, at Calibri's advances, kerning, line values and mark positions.

## Bases

| Part | Base | License | Reserved font names |
| --- | --- | --- | --- |
| Latin, digits, punctuation | Carlito 1.104 (googlefonts/carlito 605c9f29dd) | SIL Open Font License 1.1 | "Carlito" |
| Combining marks and the few letters and signs that Carlito lacks and Lato has | Lato 2.015, the design that Carlito takes Calibri's widths on, scaled by 0.926 to 0.929 | SIL Open Font License 1.1 | "Lato" |
| Arabic | Noto Sans Arabic 2.013 | SIL Open Font License 1.1 | none |
| Hebrew | Noto Sans Hebrew or Arimo's Hebrew, whichever fits Calibri's better | SIL Open Font License 1.1 | none |
| The other Latin (IPA, phonetic extensions), Cyrillic and Greek | Noto Sans 2.015 (notofonts/latin-greek-cyrillic), scaled by 0.876 to 0.885 | SIL Open Font License 1.1 | none |

Celeborn uses none of the reserved names. Every base is under the same license, so the font
stays one OFL font, with each base's copyright line kept and ours added. No glyph comes from a
font under the GPL or the LPPL.

The Arabic base is a first choice: Noto Sans Arabic maps every Arabic code point that Calibri
maps. Before the Arabic step, `tools/build/arabic_connect.py` ranks the open Arabic candidates
against Calibri, as it ranked them against Arial for Arimo CF, and a better one replaces it.
The Hebrew base is chosen before the Hebrew step by the fit of each candidate's Hebrew to
Calibri's (advances, ink boxes, mark places).

Lato 2.015 adds little: Carlito already has Lato 2's coverage, so of the 430 Latin, Cyrillic and
Greek code points that Carlito lacks, Lato has 4. Noto Sans 2.015 (OFL, no reserved name) has
all 426 that remain, Arimo 377.

Outlines are never scaled, so a borrowed glyph keeps its base's size. `tools/letter_sizes.py`
gives each base's sizes in units of an em of 2048, with their share of Carlito's (the cap height
from H, the x-height from x, the stem from the width of l, upright faces only):

| Face | Cap height | x-height | Stem |
| --- | --- | --- | --- |
| Carlito Regular | 1314 | 978 | 176 |
| Noto Sans Regular | 1462 (111.3 %) | 1098 (112.2 %) | 180 (102.4 %) |
| Arimo Regular | 1409 (107.2 %) | 1082 (110.6 %) | 180 (102.3 %) |
| Lato Regular | 1467 (111.7 %) | 1037 (106.1 %) | 182 (103.6 %) |
| Carlito Bold | 1328 | 993 | 254 |
| Noto Sans Bold | 1462 (110.1 %) | 1118 (112.6 %) | 309 (121.8 %) |
| Arimo Bold | 1409 (106.1 %) | 1082 (109.0 %) | 281 (110.6 %) |
| Lato Bold | 1481 (111.5 %) | 1051 (105.8 %) | 253 (99.6 %) |

Carlito is Lato's design drawn about a tenth smaller, so every candidate's letters, Lato's
included, stand 6 to 13 % taller than Carlito's, and none is within a few percent. The owner
allowed one uniform scale for each borrowed font (2026-11-27 11:53, asked "May XI scale each
borrowed font once, uniformly, to Carlito's size?": "ok"). So Celeborn takes the combining marks
and Lato's few letters and signs from Lato and the 426 other Latin, Cyrillic and Greek code
points from Noto Sans, the humanist design nearer Carlito's, each at one factor on both axes
for every glyph from it. Arimo gives none of these.

The size target is Calibri's own glyphs, not Carlito's (the owner, 2026-11-27 11:55).
`tools/borrowed_scale.py` gives each borrowed font one factor per style: the median, over the
code points that the font gives Celeborn, of Calibri's ink height over the borrowed glyph's,
both in em. With `--shared` it takes every code point that Calibri and the borrowed font both
map instead. The quartiles show how far one factor fits.

| Style | Noto Sans, its code points | Noto Sans, shared | Lato, its code points | Lato, shared | From Carlito's letters: Noto Sans, Lato |
| --- | --- | --- | --- | --- | --- |
| Regular | 0.885 (0.863 to 0.896, 442) | 0.886 | 1.499 (0.926 to 1.612, 49) | 0.926 (0.892 to 0.963, 2,140) | 0.897, 0.920 |
| Bold | 0.881 (0.858 to 0.897) | 0.887 | 1.390 (0.977 to 1.524) | 0.927 | 0.897, 0.920 |
| Italic | 0.881 (0.858 to 0.893) | 0.885 | 1.499 (0.937 to 1.612) | 0.927 | 0.897, 0.920 |
| Bold Italic | 0.876 (0.854 to 0.893) | 0.887 | 1.390 (1.011 to 1.524) | 0.929 | 0.897, 0.920 |

Noto Sans's code points give a tight factor. Lato's do not: 35 of its 49 are combining marks,
whose ink height is the accent's design (Calibri's accents stand about 1.5 times as tall as
Lato's flatter ones, from 1.27 to 2.86), not the font's size; its letters and signs among them
sit at 0.76 to 0.92. A factor of 1.5 would draw each borrowed mark half again too wide as well.
So Noto Sans takes the median of its own code points and Lato that of the code points it shares
with Calibri, one factor per style, recorded in the recipe.

## What Calibri maps and Carlito does not

`tools/coverage_gap.py` on the word-win faces (Calibri 6.27, Carlito 1.104). Regular and Bold
lack 1,638 of Calibri's 3,750 code points; Italic and Bold Italic lack 946 of 3,058, as
Calibri's italics have no Arabic. The 5,168 of the earlier count is the sum over the four faces.
The columns give what stays missing in Regular after each base is added.

| Group | Carlito | and Noto Sans Arabic and Lato | and Arimo |
| --- | --- | --- | --- |
| Arabic letters, marks and signs | 693 | 0 | 0 |
| Latin (IPA, phonetic extensions, Latin Extended-D and E) | 294 | 292 | 49 |
| Georgian | 174 | 174 | 174 |
| Hebrew, with points and cantillation | 134 | 134 | 1 |
| Cyrillic | 126 | 125 | 0 |
| Armenian | 98 | 98 | 98 |
| Lisu | 48 | 48 | 48 |
| Combining Diacritical Marks | 35 | 0 | 0 |
| Greek | 10 | 9 | 0 |
| Punctuation, currency, modifier letters and other symbols | 26 | 16 | 3 |
| Total | 1,638 | 896 | 373 |

With Noto Sans as well, 321 stay missing: 173 Georgian, 98 Armenian, 48 Lisu, one currency sign
(U+20C1) and the Hebrew letter U+05EF.

## Draft 1

1. Latin: Carlito's outlines at Calibri's advances (11 of 8,448 glyphs differ, the largest by
   395 units), with Calibri's kerning (54,548 of 4.1 million pairs differ; Calibri kerns in
   `GPOS`, so `open_draft.py` reads `GPOS` pairs where the Office face has no `kern` table),
   the `hhea` line values, the other values that a layout reads and Celeborn's own names.
2. Device data measured on the draft, as for Arimo CF (Calibri has no `hdmx`, `VDMX` or `LTSH`,
   so the build adds none of its own).
3. Arabic in Regular and Bold: the steps of Arimo CF on the Arabic base, then Calibri's mark
   positions (`mark`, `mkmk`).
4. Hebrew in all four faces from the chosen Hebrew base, with Calibri's mark positions.
5. The combining marks and Lato's few letters and signs from Lato, and the other Latin, Cyrillic
   and Greek from Noto Sans, each at its font's factor; the sheet shows them beside Carlito's
   letters, and the outline check allows each borrowed glyph its font's recorded factor and a
   move, nothing per glyph.
6. The code points that no base has (Georgian, Armenian, Lisu, and what the chosen Hebrew base
   lacks) stay unmapped: an empty glyph would hide the text and
   stop a program's fallback to another font. The compatifont check lists them as missing until
   a draft draws them from Noto Sans Georgian, Noto Sans Armenian and Noto Sans Lisu (all OFL).

Each draft gets its sheets, `outline_check.py` and its compatifont check against Calibri 6.27.

## The Hebrew base

The candidates are Noto Sans Hebrew 3.001 (upright only, Regular and Bold) and Arimo's Hebrew
(all four styles). The rule, set before the measure: over the Hebrew code points that Calibri
and the candidate both map (U+0590 to U+05FF and U+FB1D to U+FB4F), `borrowed_scale.py
--shared --range` gives per style the median of Calibri's ink height over the candidate's and of
the ink widths, with their quartiles. The base is the candidate whose spread (the distance
between the quartiles over the median) is smaller, summed over both axes, in Regular and Bold.
In the italic styles, a candidate without italic faces would draw upright letters: that counts
against it only where Calibri's Hebrew italic leans, which the same measure shows by
comparing Calibri's Hebrew ink widths in Italic and in Regular.

The prediction before the measure: Noto Sans Hebrew has the smaller spread in Regular and Bold,
because Arimo's Hebrew follows Arial's wider proportions, and Calibri's Hebrew italic leans, so
that the italic styles need Arimo's italic Hebrew or a slant of their own.

The measure (2026-11-27), over 133 code points for Arimo and 134 for Noto Sans Hebrew, the
spread of height plus the spread of width:

| Style | Arimo | Noto Sans Hebrew |
|---|---|---|
| Regular | 0.20 + 0.21 = 0.41 | 0.41 + 0.40 = 0.81 |
| Bold | 0.30 + 0.28 = 0.58 | 0.39 + 0.36 = 0.75 |

The prediction failed: Arimo's Hebrew fits Calibri's better in both styles, so Arimo is the
Hebrew base, borrowed after Lato and Noto Sans at its own factor. Calibri's Hebrew italic leans
(against Noto's upright Regular, the median width ratio rises from 0.948 in Regular to 1.075 in
Italic), and Arimo has italic Hebrew of its own. Calibri maps one Hebrew character that Arimo
lacks, U+05EF (yod triangle), which Noto Sans Hebrew draws; it follows Arimo as the last
borrowed font.
