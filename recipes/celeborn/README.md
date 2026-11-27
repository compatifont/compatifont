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
| The other Latin (IPA, phonetic extensions), Cyrillic and Greek | Arimo (googlefonts/arimo 22e482e2ce), the base of Arimo CF | SIL Open Font License 1.1 | none |

Celeborn uses none of the reserved names. Every base is under the same license, so the font
stays one OFL font, with each base's copyright line kept and ours added. No glyph comes from a
font under the GPL or the LPPL.

The Arabic base is a first choice: Noto Sans Arabic maps every Arabic code point that Calibri
maps. Before the Arabic step, `tools/build/arabic_connect.py` ranks the open Arabic candidates
against Calibri, as it ranked them against Arial for Arimo CF, and a better one replaces it.
The Hebrew base is chosen before the Hebrew step by the fit of each candidate's Hebrew to
Calibri's (advances, ink boxes, mark places).

Lato 2.015 adds little: Carlito already has Lato 2's coverage, so of the 430 Latin, Cyrillic and
Greek code points that Carlito lacks, Lato has 4. Arimo has 377 of them, in its Arial-like
design; they come from Arimo until an open base closer to Carlito's letters has them.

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
   Greek from Arimo.
6. The 373 code points that no base has (Georgian, Armenian, Lisu, 49 Latin letters, 3 currency
   signs and the Hebrew letter U+05EF) stay unmapped: an empty glyph would hide the text and
   stop a program's fallback to another font. The compatifont check lists them as missing until
   a draft draws them from Noto Sans Georgian, Noto Sans Armenian and Noto Sans Lisu (all OFL).

Each draft gets its sheets, `outline_check.py` and its compatifont check against Calibri 6.27.
