# Celeborn

The open font in the place of Calibri 6.27, built like Arimo CF and Tinos CF: each glyph an
outline of an open base, at Calibri's advances, kerning, line values and mark positions.

## Bases

| Part | Base | License | Reserved font names |
| --- | --- | --- | --- |
| Latin, digits, punctuation | Carlito 1.104 (googlefonts/carlito 605c9f29dd) | SIL Open Font License 1.1 | "Carlito" |
| Combining marks and the few letters and signs that Carlito lacks and Lato has | Lato 2.015, the design that Carlito takes Calibri's widths on | SIL Open Font License 1.1 | "Lato" |
| Arabic | Noto Sans Arabic 2.013 | SIL Open Font License 1.1 | none |
| Hebrew | Noto Sans Hebrew or Arimo's Hebrew, whichever fits Calibri's better | SIL Open Font License 1.1 | none |
| The other Latin (IPA, phonetic extensions), Cyrillic and Greek | Arimo (googlefonts/arimo 22e482e2ce), the base of Arimo CF, and Noto Sans 2.015 for what Arimo lacks | SIL Open Font License 1.1 | none |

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
included, stand 6 to 13 % taller than Carlito's. None is within a few percent. Draft 1 takes the
426 from the closer base by size, Arimo, and the 49 Latin letters that Arimo lacks from Noto Sans;
the owner decides whether a borrowed base may be scaled once to Carlito's size, as Carlito scaled
Lato.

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
5. The combining marks and Lato's few letters and signs from Lato; the other Latin, Cyrillic and
   Greek from Arimo, and the 49 Latin letters and 2 currency signs that Arimo lacks from Noto Sans.
6. The code points that no base has (Georgian, Armenian, Lisu, one currency sign and the Hebrew
   letter U+05EF, besides what the chosen Hebrew base lacks) stay unmapped: an empty glyph would hide the text and
   stop a program's fallback to another font. The compatifont check lists them as missing until
   a draft draws them from Noto Sans Georgian, Noto Sans Armenian and Noto Sans Lisu (all OFL).

Each draft gets its sheets, `outline_check.py` and its compatifont check against Calibri 6.27.
