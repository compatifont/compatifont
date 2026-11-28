# Sindar CF's Arabic from Noto Sans Arabic

Segoe UI has Arabic in its Regular and Bold faces, and Sindar CF draws only the Arabic letters and
digits that Noto Sans Math maps, in their mathematical forms, which do not join. On 2026-11-28 the
watch asked lane B to give Curunír CF and Sindar CF Arabic at the Office places by the steps of the
other fonts' Arabic, from Mirza or another open Arabic font that fits, and to say why. Curunír CF
took Mirza (`docs/2026-11-29-curunir-cf-arabic.md`). This note records the choice of the base for
Sindar CF, the prediction for its first draft with Arabic and its result.

## Draft 7 against Segoe UI 5.71

The check of draft 7 with the checker of `main` equals the committed check, at the level "widths".

- Segoe UI maps 695 Arabic characters in each of the Regular and Bold faces, 377 of them in U+0600
  to U+08FF and 318 presentation forms. Its italic faces map one, the Arabic letter mark U+061C.
  All four map U+FEFF too. HarfBuzz hides U+061C as it hides other default ignorable characters,
  so the Arabic step leaves it unmapped, as in Celeborn CF.
- Draft 7 maps 64 of the 695 in each upright face, from Noto Sans Math. `cmap` is a subset with
  1,270 characters missing: 631 Arabic, U+20C1 and U+FE58 in each upright face, and U+061C and
  U+20C1 in each italic face.
- `compatifont check --list Arab` lists 1,508 samples that differ, 754 in each upright face. The
  checker compares only the samples whose characters the draft maps: Segoe UI Regular checked
  against itself gives 5,652,971 samples, and draft 7's Regular face compares 1,999,941. So about
  3.65 million samples of each upright face hold Arabic that draft 7 lacks.
- Segoe UI's Arabic uses Calibri's features but its stylistic sets, swashes and number forms:
  `ccmp`, `isol`, `init`, `medi`, `fina`, `rlig`, `liga`, `calt`, `rclt`, `dlig`, `locl`, and
  `kern`, `mark` and `mkmk`. Like Calibri, and unlike Arial and Courier New, it kerns Arabic
  letters. Turning `kern` off changes the shaping of 252 of 4,802 texts of two Arabic letters,
  alone and between spaces, in Segoe UI, and of 1,326 in Calibri.

## The base

The Arabic step never scales its base, so the base's own size, weight and width decide how it fits
Segoe UI's advances. Each candidate was shaped with HarfBuzz beside Segoe UI, letter by letter in
each joining form (alone, and with a tatweel after, on both sides and before):

- how many of Segoe UI's 377 Arabic characters of U+0600 to U+08FF it maps;
- how many forms have ink wider than Segoe UI's advance and its own ink by more than 0.03 em;
- the median of the forms' ink height over Segoe UI's;
- the darkness: the share of inked pixels in the boxes of the basic letters alone, drawn by
  FreeType at 200 pixels per em.

| Candidate, against Segoe UI Regular | Maps, of 377 | Forms wider than Segoe UI's | Ink height | Darkness |
| --- | ---: | ---: | ---: | ---: |
| Segoe UI Regular itself | 377 | | | 0.277 |
| Noto Sans Arabic Regular | 377 | 290 of 908 | 1.00 | |
| Noto Sans Arabic SemiCondensed | 377 | 142 of 908 | 1.00 | |
| Noto Sans Arabic Condensed | 377 | 38 of 908 | 0.99 | 0.310 |
| Noto Sans Arabic ExtraCondensed | 377 | 28 of 908 | 0.99 | 0.312 |
| Noto Sans Arabic ExtraCondensed Light | 377 | 20 of 908 | 0.97 | 0.228 |
| Mirza Regular | 315 | 25 of 824 | 0.79 | 0.284 |

| Candidate, against Segoe UI Bold | Forms wider than Segoe UI's | Ink height | Darkness |
| --- | ---: | ---: | ---: |
| Segoe UI Bold itself | | | 0.384 |
| Noto Sans Arabic Bold | 488 of 908 | 1.05 | |
| Noto Sans Arabic ExtraCondensed Bold | 219 of 908 | 1.04 | 0.447 |
| Noto Sans Arabic Condensed SemiBold | 207 of 908 | 1.00 | 0.401 |
| Noto Sans Arabic ExtraCondensed SemiBold | 76 of 908 | 1.00 | 0.402 |
| Noto Sans Arabic ExtraCondensed Medium | 33 of 908 | 0.97 | 0.358 |
| Mirza Bold | 115 of 824 | 0.85 | 0.376 |

Noto Sans Arabic is the base, ExtraCondensed for the Regular face and ExtraCondensed SemiBold for
the Bold:

- It maps all 695 of Segoe UI's Arabic characters, the presentation forms too. Each character
  that the font maps takes Segoe UI's advance, and each one that it lacks falls back to another
  font with other widths.
- It is a sans, as Segoe UI's Arabic is, at Segoe UI's height: the median ink height is within 1 %
  of Segoe UI's in both faces.
- At its narrowest width, few of its forms are wider than Segoe UI's: 28 in the Regular and 76 in
  the Bold. At its normal width, 290 and 488 are.
- Its weights nearest Segoe UI's strokes are the Regular for the Regular face (0.312 against
  0.277; the Light is lighter by more, 0.228) and the SemiBold for the Bold (0.402 against 0.384;
  the Medium is lighter by more, 0.358).

Mirza, the base of the other fonts' Arabic, is nearer Segoe UI's darkness, but it is a fifth
smaller than Segoe UI's Arabic and maps 315 of the 377 characters. The faces are Noto Sans
Arabic's `unhinted/ttf` faces of its release 2.013, as the other Noto bases are, and the measures
above are of those faces.

## The change

The recipe takes the Arabic step with Noto Sans Arabic as Arimo CF's and Curunír CF's recipes do
with Mirza: the Office face's widths, forms, joining, kerning and places of the marks, one rise of
the Arabic per face, the hamza up, and the vowel marks up or down onto Segoe UI's ink. The step
maps each Arabic character that the base draws to its own glyph and empties the glyphs of the
Arabic that the draft had before and that no character reaches any more, here Noto Sans Math's
Arabic letters. The base goes into `bases/noto-sans-arabic-2.013/` with its license. The device
data are measured again, with F-Office's `xtask` at `39097fcc` (draft 7's were measured at
`2e955a67`), at draft 7's epoch.

## Draft 8

### Prediction, against Segoe UI 5.71, beside draft 7

From Arimo CF and Curunír CF, whose marks the step measures as it will here, and from Celeborn
CF's draft 24, whose Office font also kerns its Arabic and which the same tools built:

- Each of the Regular and Bold faces maps from 680 to 694 of Segoe UI's 695 Arabic characters,
  each with Segoe UI's advance: the level stays "widths". `cmap` stays a subset, with from 10 to
  38 characters missing over the four faces.
- Arabic shaping samples that differ (`--list Arab`): from 100,000 to 2,000,000 in the two faces
  together, of about 7.3 million new Arabic samples. At most 12,000 of them hold no mark, the count
  of Celeborn CF's draft 20 before its fixes. No pair of lam and an alef differs.
- `GSUB` and `GPOS` still differ. `GPOS.kern` is equal or differs in at most 1 % of the pairs that
  it compares (Celeborn CF's draft 24: 0.29 %).
- `glyf.xMin`, `yMin`, `xMax` and `yMax` compare more glyphs and still differ.
- Every other item keeps its result. The Italic and Bold Italic faces gain no Arabic and keep every
  item's result.
- `outline_check.py` passes on all four faces, and `tools/fonts.py check sindar-cf` rebuilds the
  files equal from the record.
- The sheets show Noto Sans Arabic's shapes moved sideways and up or down only, each form at Segoe
  UI's advance by its joining strokes.

The prediction fails if the level falls below "widths", if a count falls outside its range, if a
pair of lam and an alef differs, or if an item other than `cmap`, the Arabic shaping, `GPOS.kern`
and the glyph boxes changes its result.

### Result

The prediction fails in three clauses: `GPOS.kern` differs in more than 1 % of its pairs, the item
`kern` changes its result, and eight samples of lam before an alef differ. The sheets show a fault
that no clause named: draft 8 draws lam with alef as two joined letters, not as the lam-alef
ligature that Segoe UI and Noto Sans Arabic draw. Draft 8 is not committed; the next draft fixes
the step.

| Against Segoe UI 5.71 | Draft 7 | Draft 8 |
| --- | ---: | ---: |
| Arabic characters mapped, Regular and Bold (of 695 each) | 64 and 64 | 694 and 694 |
| `cmap`, characters missing over the four faces | 1,270 | 10 |
| Arabic shaping samples that differ (`--list Arab`) | 1,508 | 169,342 |
| `GSUB`, differing samples | 2,796,931 of 4,483,979 | 2,965,351 of 11,770,376 |
| `GPOS`, differing samples | 2,898,917 of 4,483,979 | 3,077,318 of 11,770,376 |
| `GPOS.kern`, differing pairs | 0 of 14,105 | 1,188 of 45,074 |
| `kern`, differing pairs | 0 of 31,056 | 8 of 31,056 |
| `glyf.xMin`, largest difference | 676 | 7,928 |

- The level stays "widths". The 10 missing characters are U+061C in each face and U+20C1 and
  U+FE58 as before.
- Of the 169,342 differing samples, 162,450 are the end of ayah U+06DD and an Arabic-Indic digit,
  each with a mark after it, which wait for the vowel marks. 1,080 hold no mark: a letter of the
  seen and sad groups before a letter of the reh and yeh groups. Segoe UI's `liga` gives both
  letters other glyphs there, one for each, with a seen 171 units narrower and a yeh 342 units
  narrower, and the step looked for alternates with the ligature features off. The eight samples of
  lam before an alef have the same cause: Segoe UI's `rlig` gives lam and alef two glyphs of their
  own, and so does Noto Sans Arabic's, but the draft keeps the plain forms. The width of the pair is
  equal, its share between the two glyphs is not, and the plain forms do not make the ligature.
- `GPOS.kern`: all 1,188 pairs hold a presentation form that Segoe UI kerns, such as reh before
  the lam-alef U+FEF7. The step shaped no presentation form beside another character.
- `kern`: Segoe UI draws the ornate parentheses U+FD3E and U+FD3F with the glyphs of its
  parentheses, which its `kern` table kerns. Draft 7 shared them too; draft 8 draws them from
  Noto Sans Arabic.
- `glyf`: Noto Sans Arabic sets the bismillah U+FDFD on one line, about 16,000 units wide, where
  Segoe UI stacks it in about 2,050 units. Centred on Segoe UI's advance, it reaches about 7,000
  units into the text on each side. The widest of the open fonts' other Arabic glyphs is under
  three times as wide as the Office glyph's ink.
- `LTSH`, `hdmx` and `hmtx` compare more and stay equal; every other item keeps its result. The
  italic faces gain an empty `arab` script in `GSUB` and `GPOS`, as Celeborn CF's italic faces
  have, and no glyph.

## Draft 9

### The change

`tools/build/arabic_observed.py`:

- sees the glyphs that the ligature features give one for one, as Segoe UI's two glyphs of lam
  with alef and its narrower seen, as alternates, which the step draws from the base's shaping of
  the same text, so lam with alef takes Noto Sans Arabic's two glyphs of its ligature;
- shapes each presentation form beside each letter, common character and presentation form, so
  that their kerning is seen;
- leaves out a character whose Office glyph is the glyph of a character outside the Arabic
  blocks, which keeps the draft's glyph as the Office face shares it, and a character whose base
  glyph's ink is more than four times as wide as the Office glyph's.

The device data are measured again, as the faces change.

### Prediction, against Segoe UI 5.71, beside draft 8

- Each of the Regular and Bold faces maps 693 of Segoe UI's 695 Arabic characters, all but U+061C
  and U+FDFD: `cmap` has 12 characters missing. The level stays "widths".
- Arabic shaping samples that differ: fewer than draft 8's 169,342. At most 100 of them hold no
  mark, and none holds lam before an alef without a mark.
- `GPOS.kern` differs in at most 100 pairs, and `kern` is equal again.
- `glyf.xMin` and `glyf.xMax` still differ, with a largest difference of at most 2,000 units.
- Every other item keeps draft 8's result, and the italic faces keep theirs.
- `outline_check.py` passes on all four faces, and `tools/fonts.py check sindar-cf` rebuilds the
  files equal from the record.
- The sheets show lam with each alef as Noto Sans Arabic's lam-alef ligature.

The prediction fails if a count falls outside its range, if `kern` differs, or if lam with alef
does not show the ligature.

### Result

The prediction fails in one clause: the sheets show the ligature for lam with alef with a hamza
above and with a madda, but not for lam with the plain alef or with alef with a hamza below. The
counts all hold.

| Against Segoe UI 5.71 | Draft 8 | Draft 9 |
| --- | ---: | ---: |
| Arabic characters mapped, Regular and Bold (of 695 each) | 694 and 694 | 693 and 693 |
| `cmap`, characters missing over the four faces | 10 | 12 |
| Arabic shaping samples that differ (`--list Arab`) | 169,342 | 168,262 |
| Of them without a mark | 1,080 | 0 |
| `GSUB`, differing samples | 2,965,351 of 11,770,376 | 2,964,271 of 11,770,374 |
| `GPOS`, differing samples | 3,077,318 of 11,770,376 | 3,077,318 of 11,770,374 |
| `GPOS.kern`, differing pairs | 1,188 of 45,074 | 0 of 45,074 |
| `kern`, differing pairs | 8 of 31,056 | 0 of 31,056 |
| `glyf.xMin`, largest difference | 7,928 | 676 |
| `glyf.xMax`, largest difference | 7,927 | 1,367 |

- The two characters that each upright face leaves out are U+061C and U+FDFD. The step keeps the
  draft's glyphs of the ornate parentheses U+FD3E and U+FD3F, which Segoe UI shares with its
  parentheses. Of the differing samples, 164,160 hold the end of ayah U+06DD and 4,102 other
  samples, all with a mark: they wait for the vowel marks.
- Every other item keeps draft 8's result. The italic faces equal draft 8's byte for byte.
- The step's own comparison with Segoe UI finds every form, ligature, kerning text and mark equal
  in both upright faces, and 120 of 720 texts of the number signs, U+0600 before Arabic-Indic
  digits, with other advances.
- `outline_check.py` failed at first on 62 glyphs of each upright face: the Arabic letters and
  digits that the draft borrowed from Noto Sans Math, which the Arabic step empties as it
  replaces them. The check compared each empty glyph with Noto Sans Math's outline. It now passes
  a borrowed glyph without contours that no character maps to, as it passes an empty glyph of
  the base, and with that it passes on all four faces.
- `tools/fonts.py check sindar-cf` rebuilds the 16 files equal from the record.
- The sheets: lam with alef takes Noto Sans Arabic's two glyphs of its ligature only where Noto's
  alef part fits Segoe UI's alef part. Noto's alef part for the plain alef is 23 units wider than
  Segoe UI's, over the 10 units that the step allows, and the step then draws the plain final
  alef beside the ligature's lam part, which shows an extra upright stroke. The same holds with a
  hamza below. Segoe UI and Noto Sans Arabic both split the ligature's ink unevenly between the
  two glyphs, so the ink of one glyph is no measure of the room.

## Draft 10

### The change

`tools/build/arabic_observed.py` keeps the base's form of a letter when the base draws the letter
and a letter beside it both with other glyphs than their plain forms: one shape split into two
glyphs, as Noto Sans Arabic's lam with alef, which the plain form of either would break apart.
Only the outlines of the two alef parts of each upright face change, so the device data stay.

### Prediction, against Segoe UI 5.71, beside draft 9

- Every item of the check keeps draft 9's result and counts, but the `glyf` items, whose counts
  change by at most 4 glyphs over the four faces.
- `outline_check.py` passes on all four faces, and `tools/fonts.py check sindar-cf` rebuilds the
  files equal from the record.
- The italic faces equal draft 9's byte for byte.
- The sheets show lam with each of the four alefs as Noto Sans Arabic's lam-alef ligature, in
  both upright faces.

The prediction fails if an item other than `glyf` changes, or if lam with an alef does not show
the ligature.

### Result

The prediction holds. The device data had to be measured again, as the build refuses data measured
on other faces; only the digests of the faces in their headers changed, and every measured value
stayed.

- Every item of the check keeps draft 9's result and counts, but `glyf.yMax`, which differs in
  12,926 of 13,811 glyphs, one fewer. The list of differing Arabic samples equals draft 9's. The
  level stays "widths": `cmap` misses 12 characters; the `glyf` boxes, `GSUB` and `GPOS` differ;
  every other item is equal, or absent as in Segoe UI.
- The italic faces equal draft 9's byte for byte.
- `outline_check.py` passes on all four faces. In the Regular and Bold faces, 1,703 and 1,704
  glyphs are Noto Sans Arabic's at their places and the face's one rise, 31 and 30 have their
  hamza moved up, 41 vowel marks are moved up or down, and 62 glyphs borrowed from Noto Sans
  Math are empty.
- `tools/fonts.py check sindar-cf` rebuilds the 16 files equal from the record.
- The sheets show lam with each of the four alefs, and the presentation forms U+FEF7, U+FEFB and
  U+FEFC, as Noto Sans Arabic's ligature in both upright faces, at Segoe UI's advances. These were
  looked at: `tools/build/arabic_view.py` with Segoe UI, draft 10 and Noto Sans Arabic, Regular
  and Bold; `tools/build/mark_sheet.py` with lam and each alef, seen before reh and yeh, the
  ornate parentheses and the end of ayah; the first page of the glyph sheet and the sheets of the
  hamzas and the vowel marks of each upright face; and the cover.
- What stays for the vowel marks: 168,262 Arabic samples differ, each with a mark, 164,160 of
  them with the end of ayah U+06DD.
