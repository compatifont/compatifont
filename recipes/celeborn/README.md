# Celeborn

The open font in the place of Calibri 6.27, built like Arimo CF and Tinos CF: each glyph an
outline of an open base, at Calibri's advances, kerning, line values and mark positions.

## Bases

| Part | Base | License | Reserved font names |
| --- | --- | --- | --- |
| Latin, digits, punctuation | Carlito 1.104 (googlefonts/carlito 605c9f29dd) | SIL Open Font License 1.1 | "Carlito" |
| Arabic | Noto Sans Arabic 2.013 | SIL Open Font License 1.1 | none |
| Hebrew, Cyrillic, Greek, more Latin and combining marks | Arimo (googlefonts/arimo 22e482e2ce), the base of Arimo CF | SIL Open Font License 1.1 | none |

Celeborn uses none of the reserved names. Every base is under the same license, so the font
stays one OFL font, with each base's copyright line kept and ours added. No glyph comes from a
font under the GPL or the LPPL.

The Arabic base is a first choice: Noto Sans Arabic maps every Arabic code point that Calibri
maps. Before the Arabic step, `tools/build/arabic_connect.py` ranks the open Arabic candidates
against Calibri, as it ranked them against Arial for Arimo CF, and a better one replaces it.
For the Hebrew, Noto Sans Hebrew (OFL) is measured against Arimo's Hebrew by the same dimension
check before the Hebrew step.

## What Calibri maps and Carlito does not

`tools/coverage_gap.py` on the word-win faces (Calibri 6.27, Carlito 1.104). Regular and Bold
lack 1,638 of Calibri's 3,750 code points; Italic and Bold Italic lack 946 of 3,058, as
Calibri's italics have no Arabic. The 5,168 of the earlier count is the sum over the four faces.

| Group | Regular | With Arimo and Noto Sans Arabic |
| --- | --- | --- |
| Arabic letters, marks and signs | 693 | 0 |
| Latin (IPA, phonetic extensions, Latin Extended-D and E) | 294 | 49 |
| Georgian | 174 | 174 |
| Hebrew, with points and cantillation | 134 | 1 |
| Cyrillic | 126 | 0 |
| Armenian | 98 | 98 |
| Lisu | 48 | 48 |
| Combining Diacritical Marks | 35 | 0 |
| Greek | 10 | 0 |
| Punctuation, currency, modifier letters and other symbols | 26 | 3 |
| Total | 1,638 | 373 |

## Draft 1

1. Latin: Carlito's outlines at Calibri's advances (11 of 8,448 glyphs differ, the largest by
   395 units), with Calibri's kerning (54,548 of 4.1 million pairs differ; Calibri kerns in
   `GPOS`, so `open_draft.py` reads `GPOS` pairs where the Office face has no `kern` table),
   the `hhea` line values, the other values that a layout reads and Celeborn's own names.
2. Device data measured on the draft, as for Arimo CF (Calibri has no `hdmx`, `VDMX` or `LTSH`,
   so the build adds none of its own).
3. Arabic in Regular and Bold: the steps of Arimo CF on the Arabic base, then Calibri's mark
   positions (`mark`, `mkmk`).
4. Hebrew in all four faces from Arimo's Hebrew, with Calibri's mark positions.
5. Cyrillic, Greek, the further Latin and the combining marks from Arimo.
6. Georgian, Armenian, Lisu, the remaining 49 Latin letters, 3 currency signs and the Hebrew
   letter U+05EF stay empty glyphs
   with Calibri's advances, so that text in them lays out with Calibri's widths; their outlines
   come in a later draft from Noto Sans Georgian, Noto Sans Armenian and Noto Sans Lisu (all OFL).

Each draft gets its sheets, `outline_check.py` and its compatifont check against Calibri 6.27.
