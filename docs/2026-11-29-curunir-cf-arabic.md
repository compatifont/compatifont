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
