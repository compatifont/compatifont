# Curunír CF's Arabic from Mirza

Courier New has Arabic in its Regular and Bold faces, and Curunír CF had none. On 2026-11-28 the
watch asked lane B to give Curunír CF and Sindar CF Arabic at the Office places by the steps of the
other fonts' Arabic, from Mirza or another open Arabic font that fits, and to say why. This note
records the choice of the base for Curunír CF, the prediction for the first draft with Arabic and
its result.

## Draft 3 against Courier New 6.95

The check of draft 3 with the checker of `main` equals the committed check, at the level "widths".
Courier New maps 758 Arabic characters in each of the Regular and Bold faces, 377 of them in U+0600
to U+08FF and 381 presentation forms; its italic faces map none. Draft 3 maps none of them: `cmap`
is a subset with 1,524 characters missing, the Arabic of the two upright faces and two other
characters in each of the four faces, and `compatifont check --list Arab` lists no sample. Courier
New's Arabic uses Arial's `GSUB` and `GPOS` features but Arial's `ss01`: `ccmp`, `isol`, `init`,
`medi`, `fina`, `rlig`, `liga`, `calt`, `rclt`, `dlig`, `locl`, and `kern`, `mark` and `mkmk`. Its
Arabic letters are all one cell wide, as its Latin letters are.

## The base

The Arabic step never scales its base, so the base's own size, weight and width decide how it fits
Courier New's cell. Each candidate was shaped with HarfBuzz beside Courier New, letter by letter in
each joining form (alone, and with a tatweel after, on both sides and before): how many of Courier
New's characters it maps, how many forms have ink wider than Courier New's advance and its own ink
by more than 0.03 em (they reach into a neighbour's cell), and the median of the forms' ink height
over Courier New's.

| Candidate, against Courier New Regular | Maps, of 377 | Forms wider than Courier New's | Ink height |
| --- | ---: | ---: | ---: |
| Mirza Regular | 315 | 168 of 824 | 0.95 |
| Amiri Typewriter Regular | 96 | 8 of 232 | 0.97 |
| Cascadia Mono Light | 291 | 67 of 896 | 1.12 |
| Kawkab Mono Regular | 101 | 153 of 228 | 1.55 |
| Noto Sans Arabic ExtraCondensed Light | 377 | 175 of 908 | 1.16 |

Mirza is the base, as for Arimo CF, Tinos CF and Celeborn CF:

- It maps 315 of Courier New's 377 characters. Each character that the font maps takes Courier
  New's advance, and each one that it lacks falls back to another font with other widths, so the
  share that it maps matters most for a font that tracks a layout.
- It is a Naskh, as Courier New's Arabic is, at Courier New's height.
- Of its 168 forms wider than Courier New's, 141 are isolated or final forms, which stand before a
  space or a letter that does not join: they reach into that space, as the letters of an Arabic
  typewriter do. 24 medial forms reach about 0.09 em into the next letter's joining stroke. In the
  Bold face, 237 forms are wider, 186 of them isolated or final.
- The build tools have drawn its Arabic for three fonts.

Amiri Typewriter, an Arabic drawn for a typewriter's one cell, fits the cell best, but it has no
tatweel, from which the Arabic step takes the height of its joining strokes, and it maps 96
characters only. Cascadia Mono's font files carry, beside the terms of the Open Font License, a
license entry of Microsoft's that allows other uses only as the terms of a Microsoft product
permit, so it is left out. Kawkab Mono is half again as tall and maps 101 characters. Noto Sans
Arabic maps every character, but its sans letters are a sixth taller than Courier New's and are as
often too wide as Mirza's at its narrowest width.

## The change

The recipe takes the Arabic step with Mirza as Arimo CF's and Tinos CF's recipes do: the Office
face's widths, forms, joining, kerning and places of the marks, one rise of the Arabic per face,
the hamza up, and the vowel marks up or down onto Courier New's ink. The device data are measured
again, with F-Office's `xtask` at `39097fcc` (draft 3's were measured at `907bf33c6c`), at draft
3's epoch. The tools are those of `main`, which have changed since draft 3 in steps that do not
draw Arabic too.

## Draft 4

### Prediction, against Courier New 6.95, beside draft 3

From Arimo CF and Tinos CF, whose Office fonts have the same Arabic features and whose drafts take
the same step from Mirza, and from Celeborn CF, whose recipe also leaves unmapped what its bases
lack:

- Each of the Regular and Bold faces maps from 600 to 700 of Courier New's 758 Arabic
  characters, and each with Courier New's advance: the level stays "widths". `cmap` stays a subset,
  with from 120 to 320 characters missing. The italic faces map no Arabic.
- Arabic shaping samples that differ (`--list Arab`): from 100,000 to 1,000,000 in the two faces
  together, at least nine in ten of them with a mark. No pair of lam and an alef differs.
- `GSUB` and `GPOS` still differ; `GPOS.kern` stays equal.
- `glyf.xMin`, `yMin`, `xMax` and `yMax` compare more glyphs and still differ.
- Every other item keeps its result.
- The Italic and Bold Italic faces change in no item of the check.
- `outline_check.py` passes on all four faces, and `tools/fonts.py check curunir-cf` rebuilds the
  faces equal from the record.
- The sheets show Mirza's shapes moved sideways and up only, each form at Courier New's advance
  by its joining strokes, and the wide isolated and final forms reaching into the space after them.

The prediction fails if the level falls below "widths", if a count falls outside its range, if a
pair of lam and an alef differs, or if an item other than `cmap`, the Arabic shaping and the glyph
boxes changes its result.

### Result

Every predicted item held but one: `OS/2.ulCodePageRange` changed its result, from "differs" to
"equal".

| Item, against Courier New 6.95 | Draft 3 | Draft 4 |
| --- | ---: | ---: |
| Arabic characters mapped, Regular and Bold (of 758 each) | none | 688 and 687 |
| `cmap`, characters missing over the four faces | 1,524 | 149 |
| Arabic shaping samples that differ (`--list Arab`) | none listed | 186,946 |
| `GSUB`, differing samples | 5,174,924 of 8,448,588 | 5,252,102 of 18,214,988 |
| `GPOS`, differing samples | 5,933,232 of 8,448,588 | 6,120,178 of 18,214,988 |
| `GPOS.kern` | equal | equal |
| Glyph boxes compared | 9,680 | 11,055 |
| `OS/2.ulCodePageRange` | differs | equal |

- `OS/2.ulCodePageRange`: the tools of `main` take the Office face's second code page range
  (`open_draft.py`, from Tinos CF's work), which draft 3 predates. The bits that draft 3 lacked
  in the Regular and Bold faces, 19 and 29 of the second range, are the Arabic code pages 864 and
  708. The prediction missed this tool change.
- Each face maps every Arabic character that Mirza draws. The 70 characters that the Regular face
  lacks and the 71 of the Bold face are the ones that Mirza lacks or draws with an empty glyph;
  Mirza's Bold face lacks U+FDF2 as well. The description lists them as not covered.
- The 186,946 samples are 93,473 in each face; 153,026 of them are four characters long. 186,932
  hold a mark. The other 14 are, in each face, the five presentation forms of shadda with a vowel
  (U+FC5E to U+FC62), which Courier New sets as marks without an advance and the draft gives a cell,
  and runs of two and three high hamzas (U+0674), which shape to another count of glyphs. No pair of
  lam and an alef differs. The marks stand where the step's measured moves put them, and the
  differences left are for the work on the vowel marks.
- `GPOS.kern` compares no pair: neither Courier New nor the draft kerns its Arabic.
- Every other item keeps its result, and the level stays "widths". The Italic and Bold Italic faces
  equal draft 3's byte for byte, and so does their device data but for the commit of the `xtask`
  that measured it.
- `outline_check.py` passes on all four faces. In each of the Regular and Bold faces, 1,596 glyphs
  are Mirza's at the face's one rise (50 units in the Regular, 68 in the Bold) and their places, 40
  and 39 with the hamza moved up, and 46 vowel marks moved up or down onto Courier New's mark ink;
  eight of those moves are large (from 1,490 to 1,549 units down), as Courier New draws those marks
  of U+08E4 to U+08F5 low and lifts them by `GPOS`.
- These were looked at: `arabic_view.py` with Courier New and draft 4, Regular and Bold, one above
  the other; the first page of the glyph sheet of each face, the sheets of the hamzas and the vowel
  marks; and the cover, which now sets Arabic and credits Mirza. Each form is Mirza's glyph at
  Courier New's cell, joined by its strokes. Mirza's strokes are darker than Courier New's thin
  Arabic, and its wide isolated and final forms, such as seen and sad, reach further into the space
  after them than Courier New's, without touching the next letter in the sheets.
- The widest glyphs have ink over one and a half of Courier New's cells: the number signs U+0600 to
  U+0604, which span the digits after them; 17 two-letter ligatures of the presentation forms in the
  Regular face and 36 in the Bold, such as jeem with meem (U+FCA8), which take Mirza's ligature and
  reach up to about one cell into the character after them; the final forms of sad and dad in both
  faces; and in the Bold face also the isolated forms of sad, dad and three letters drawn from them
  (U+069D, U+069E, U+06FB). They keep Courier New's advances, so the layout does not change; a
  narrower drawing of them is left for later.
- `tools/fonts.py check curunir-cf` rebuilds the 16 files equal from the record.
