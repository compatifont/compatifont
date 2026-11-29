# The Arabic marks against the Office fonts

On 2026-11-28 the watch asked lane B, as the last item of the Arabic work, to fix the Arabic vowel
marks where the checks still differ. This note records where the checks of the five fonts with
Arabic differ in samples with marks, the causes, the changes of the Arabic step, and the
prediction and result of each draft.

## The checks on main at 2b12e33

`compatifont check --list Arab` of each font against its Office family, Regular and Bold faces
together. Every font keeps the level "widths".

| Font | Arabic shaping samples that differ | The largest causes |
| --- | ---: | --- |
| Arimo CF draft 19 | 360,032 | Lam, lam and heh with a mark after each lam (358,720); U+0674 with two marks (1,312) |
| Tinos CF draft 17 | 360,032 | The same, in the same counts |
| Celeborn CF draft 24 | 23,254,517 | The marks at Mirza's places, alone or on a letter |
| Curunír CF draft 4 | 186,946 | Marks without a letter (152,660); lam, lam and heh with a mark after each lam (29,768) |
| Sindar CF draft 10 | 168,262 | The end of ayah U+06DD with a mark before its digit (162,450) |

The causes, in the order of the work:

1. **Marks at two places of a ligature.** Arial, Times New Roman and Courier New draw lam, lam and
   heh (or heh goal), alone or after alef, feh or U+06A7, as one glyph also when marks stand
   between the letters. The glyph is the same wherever the marks stand, one place or several, and
   each mark stands where it stands alone. The step writes a rule for marks at one place, so marks
   after both lams break the ligature into its letters: the samples of Arimo CF and Tinos CF that
   differ in their count of glyphs are all of this kind.
2. **A mark between a number sign and its digits.** All five Office faces still give the digits
   after a number sign (U+0600 to U+0605, U+06DD and others) their small forms with a mark between
   the sign and the digits, and leave their places as without the sign. No draft does: the digits
   stay full size. `tools/build/sign_marks.py` shapes each sign with each mark and one to three equal
   digits. In Arimo CF draft 19, 11,400 of the 15,200 texts with one digit differ in each upright
   face, and the same in Tinos CF draft 17. The check samples these texts only for Segoe UI.
3. **Celeborn CF's marks stand where Mirza places them**, as its recipe says (`marks =
   "borrowed"`), not at Calibri's places.
4. **Marks without a letter.** Calibri and Courier New give marks without a letter before them
   other places than the drafts do, and Courier New draws some pairs of them as one glyph.
5. **U+0674 with two marks.** Arial and Times New Roman draw high hamza and a second mark as one
   glyph and place the mark between them on it; the drafts leave that mark at the glyph's origin.

## The change for causes 1 and 2

`tools/build/arabic_observed.py`, each rule with a test that fails without it:

- `marks_anywhere`: a ligature whose variants with marks give one Office glyph after each
  component where marks were seen joins, in the draft, by a ligature lookup that skips marks,
  after its plain ligature lookups. Draft 20 had context rules for marks at several places at
  once in its place (`combined_places`); its result below shows why they were not enough.
- A place where marks alone keep the letters apart, such as after alef before lam, lam and heh,
  is allowed when the letters after it, or before it, are a ligature of their own: that ligature
  joins first, so the lookup that skips marks finds the letters no longer there. A new phase of
  observations (`look_apart`) shapes each mark at such a place with marks at a place of the
  variant. The Office face must draw the letters as the variant then, and the offsets of the
  marks on it give the variant's anchors for that component.
- `skips_marks`: a number sign's rule skips marks when the Office face gives its digits the same
  glyphs with each mark after the sign, and the first mark before each digit. The places of the
  digits stay with a rule that does not skip marks, as in the Office faces.

## Arimo CF draft 20

Tinos CF waited for Arimo CF's result, so the prediction's Tinos CF draft 18 was not built.

### Prediction, each against its Office font beside its draft on main

- Arabic shaping samples that differ (`--list Arab`): from 360,032 to at most 2,000 in each font.
  None of the 358,720 samples of lam, lam and heh or heh goal with marks at two places differs.
  The 1,312 samples of U+0674 with two marks still differ.
- `sign_marks.py`, in each upright face: no text with one digit differs (11,400 before); with two
  or with three digits, at most 1,900 differ, the texts whose sign and digits without the mark
  differ already.
- `GSUB` and `GPOS` still differ, in fewer samples; `GPOS.kern` stays equal. Every other item keeps
  its result, and the italic faces change in no item.
- The device data, measured again, differ from the old only in the face digests of their headers.
- `outline_check.py` passes on all four faces of each font, and `tools/fonts.py check` rebuilds
  each font equal from its record.
- `mark_sheet.py` shows lam, lam and heh with a mark after each lam as one shape, with alef before
  it and without.

The prediction fails if a count falls outside its range, if a sample of lam, lam and heh with
marks at two places still differs, or if an item other than the Arabic shaping changes its result.

### Result

The prediction failed.

- Arabic shaping samples that differ: 71,232, beyond the range. 69,920 of them are alef, a mark,
  then lam, lam and heh or heh goal with a mark after one lam: Arial draws all four letters as the
  variant of the four, with the mark after alef on it, and the draft keeps alef apart. Draft 19
  draws them as draft 20 does; the check samples them now because the draft's new context rules
  give it new contexts to sample. Arial keeps alef apart only when no mark stands after a lam: lam,
  lam and heh then join first, by the plain ligature. A lookup that skips marks after the plain one
  does the same, and the context rules of draft 20 do not.
- None of the samples of lam, lam and heh with marks at two places, or of alef or feh before them
  with marks after both lams, differs. The 1,312 samples of U+0674 with two marks still differ.
- `sign_marks.py`: 11,400 texts with one digit still differ in each upright face. The step's shaper
  gives each character its own cluster, and `skips_marks` looked for the mark's glyph in the sign's
  cluster, so no rule skipped marks. Its test face put the mark in the sign's cluster; it now
  gives each character its own, as the step's shaper does, and fails without the fix.
- `OS/2.ulCodePageRange` changed from "differs" to "equal": draft 19 was built before #42 gave the
  drafts the Office face's code pages. The prediction missed this tool change.
- The device data differ only in the face digests of their headers, and every other item keeps
  its result.

## Arimo CF draft 21

Tinos CF waited again, so its draft 18 was not built.

### Prediction, each against its Office font beside its draft on main

- Arabic shaping samples that differ (`--list Arab`): at most 2,000 in each font. No sample of
  lam, lam and heh or heh goal, alone or after alef, feh or U+06A7, differs, wherever its marks
  stand. The samples of U+0674 with two marks still differ, from 1,000 to 1,500.
- `sign_marks.py`, in each upright face: no text with one digit differs; with two or with three
  digits, at most 3,800 differ.
- `GSUB` and `GPOS` still differ, in fewer samples; `GPOS.kern` stays equal. In Arimo CF,
  `OS/2.ulCodePageRange` becomes equal, as in draft 20. Every other item keeps its result, and the
  italic faces change in no item.
- The device data, measured again, differ from the old only in the face digests of their headers.
- `outline_check.py` passes on all four faces of each font, and `tools/fonts.py check` rebuilds
  each font equal from its record.
- `mark_sheet.py` shows lam, lam and heh with a mark after each lam as one shape, with alef before
  it and without, and alef with a mark before them as part of that shape.

The prediction fails if a count falls outside its range, if a sample of lam, lam and heh with
marks differs, or if an item other than the Arabic shaping and Arimo CF's code pages changes its
result.

### Result

The prediction failed.

- Arabic shaping samples that differ: 107,332, beyond the range. 105,320 of them are the four
  letters with alef first, with marks after both lams (36,100) or after alef and one lam
  (69,920). HarfBuzz gives the marks inside a ligature the ligature's cluster, and `look_apart`
  looked for the marks after alef by their cluster, so it saw the letters apart with every mark.
  The four letters with alef then stayed out of the lookup that skips marks, and without the
  context rules of draft 20 the samples with marks after both lams differ again, as in draft 19.
  `look_apart` now tells the marks apart by their order, and the texts of marks on ligatures
  carry which of their marks the step measures; its test face gives the marks the ligature's
  cluster, as HarfBuzz does, and fails without the fix.
- No sample of lam, lam and heh or heh goal alone, or of feh or U+06A7 before them, differs. The
  1,312 samples of U+0674 with two marks still differ.
- `sign_marks.py`: no text differs in either upright face, with one, two or three digits.
- `OS/2.ulCodePageRange` is equal, the device data differ only in the face digests of their
  headers, and every other item keeps its result.

## Arimo CF draft 22

Tinos CF waited again, so its draft 18 was not built.

### Prediction, each against its Office font beside its draft on main

- Arabic shaping samples that differ (`--list Arab`): at most 2,000 in each font. No sample of
  lam, lam and heh or heh goal, alone or after alef, feh or U+06A7, differs, wherever its marks
  stand. The samples of U+0674 with two marks still differ, from 1,000 to 1,500.
- `sign_marks.py`: no text differs in any upright face, with one, two or three digits.
- `GSUB` and `GPOS` still differ, in fewer samples; `GPOS.kern` stays equal. In Arimo CF,
  `OS/2.ulCodePageRange` becomes equal, as in drafts 20 and 21. Every other item keeps its result,
  and the italic faces change in no item.
- The device data, measured again, differ from the old only in the face digests of their headers.
- `outline_check.py` passes on all four faces of each font, and `tools/fonts.py check` rebuilds
  each font equal from its record.
- `mark_sheet.py` shows lam, lam and heh with a mark after each lam as one shape, with alef before
  it and without, and alef with a mark before them as part of that shape.

The prediction fails if a count falls outside its range, if a sample of lam, lam and heh with
marks differs, or if an item other than the Arabic shaping and Arimo CF's code pages changes its
result.

### Result

The prediction failed, with 107,336 Arabic shaping samples that differ, of the same kinds as in
draft 21. `look_apart` now saw Arial join alef with lam, lam and heh for 92 of the 95 marks after
alef. The other three, U+0653 to U+0655, compose with alef into another letter (U+0622, U+0623 and
U+0625), in the Office face and the draft alike, so the text no longer holds alef; the step took
them for letters kept apart and left the four letters with alef out again. `apart_seen` now leaves
out a mark that composes with the letter before it, with a test that fails without it. The step,
run again on the cached observations of draft 22 with that change, takes both four-letter
ligatures with alef. `sign_marks.py`, the code pages and the device data gave the results of
draft 21.

## Arimo CF draft 23 and Tinos CF draft 18

### Prediction

The prediction of draft 22, for Arimo CF draft 23 and Tinos CF draft 18.

### Result for Arimo CF draft 23

The prediction failed by a little: 2,088 Arabic shaping samples differ, from 360,032.

- 1,312 are U+0674 with two marks, as predicted.
- 776 are lam, lam and heh or heh goal after alef with shadda (U+0651) after alef or after a lam
  and another mark after the other lam, which the prediction said would not differ. Their glyphs
  are equal, and shadda stands 40 to 100 units off. The draft places shadda on the four letters
  with a rule that moves it by the glyphs of the ligature and its marks. Shadda after alef and
  after a lam have the same glyphs there, so the rule takes the move of most texts, as
  `mark_moves` says of marks on ligatures. This change leaves it so.
- Every other sample of lam, lam and heh or heh goal with marks is equal, wherever its marks
  stand.
- `sign_marks.py`: no text differs in either upright face, with one, two or three digits.
- `OS/2.ulCodePageRange` is equal, the device data differ only in the face digests of their
  headers, and every other item keeps its result.

### Prediction for Tinos CF draft 18, revised after Arimo CF draft 23 and before its build

Times New Roman has the same Arabic lookups as Arial, so Tinos CF follows Arimo CF draft 23:

- Arabic shaping samples that differ: from 1,500 to 3,000. All of them are U+0674 with two marks
  or hold shadda in lam, lam and heh or heh goal after alef.
- `sign_marks.py`: no text differs in either upright face, with one, two or three digits.
- `GSUB` and `GPOS` still differ, in fewer samples; `GPOS.kern` stays equal. Every other item keeps
  its result, and the italic faces change in no item.
- The device data, measured again, differ from the old only in the face digests of their headers.
- `outline_check.py` passes on all four faces, and `tools/fonts.py check tinos-cf` rebuilds the
  font equal from its record.

The prediction fails if a count falls outside its range, if a sample of another kind differs, or
if an item other than the Arabic shaping changes its result.

### Result for Tinos CF draft 18

The prediction failed in one clause: 2,088 Arabic shaping samples differ, from 360,032, inside the
range, of the two kinds that it named, but `post.italicAngle` changed from "differs" to "equal".

- 1,312 are U+0674 with two marks, and 776 hold shadda in lam, lam and heh or heh goal after alef,
  with equal glyphs and shadda 100 to 200 units off, as in Arimo CF.
- `post.italicAngle` is equal because `2ecf88c` gave the drafts the Office face's italic angle
  after draft 17 was built. The prediction missed this tool change, as draft 20's missed the code
  pages of Arimo CF.
- `sign_marks.py`: no text differs in either upright face, with one, two or three digits.
- `GSUB` and `GPOS` differ in fewer samples, `GPOS.kern` stays equal, and every other item keeps its
  result. The device data differ only in the face digests of their headers.
- `outline_check.py` passes on all four faces of both fonts.
- `tools/build/mark_sheet.py` with Times New Roman or Arial, the new draft and the draft of `main`,
  Regular and Bold, was looked at: lam, lam and heh join as in the Office face with marks after
  either lam, with alef or another letter before them and with heh goal, and the number signs take
  the small digits after a mark. The Office faces draw those small digits larger than Mirza's.

## Sindar CF draft 11 and Curunír CF draft 5

Arimo CF draft 23 and Tinos CF draft 18 merged with the change above. Sindar CF and Curunír CF are
built again with it. Curunír CF draft 4 was also built before two changes of the Arabic step that
merged with Sindar CF: the ligature features' one-for-one glyphs and the presentation forms'
kerning (`304b641`), and both glyphs of a shape that the base splits in two (`e6e425a`).

Before the builds, `sign_marks.py` finds 9,500 of the 15,200 texts with one digit different in
each upright face of Sindar CF draft 10 (9,500 with two and with three digits too), and none in
Curunír CF draft 4: Courier New's digits after a sign with a mark are the drafts' already.

### Prediction, each against its Office font beside its draft on main

- Sindar CF: Arabic shaping samples that differ, from 168,262 to between 2,000 and 6,000. None of
  the 164,160 samples of U+06DD with a mark before its digit differs. The other samples may stay:
  U+08BA with a mark before U+08BA (2,790), lam, lam and heh with three marks after the second lam
  (1,212), and 100 others.
- Curunír CF: Arabic shaping samples that differ, from 186,946 to between 155,000 and 159,000.
  None of the 29,768 samples of lam, lam and heh with a mark after each lam, alone or after alef,
  differs. The 152,660 samples of marks without a letter stay, and so may the others: U+0674 with
  marks, and alef, alef, lam, lam and heh with a mark.
- `sign_marks.py`, in each upright face: Sindar CF, no text with one digit differs, and with two or
  with three digits at most 1,235 and 6,935, the texts whose sign and digits without the mark
  differ already; Curunír CF, no text differs.
- `GSUB` and `GPOS` still differ, in fewer samples; `GPOS.kern` stays equal where it is equal.
  Every other item keeps its result, and the italic faces change in no item.
- The device data, measured again, differ from the old only in the face digests of their headers.
- `outline_check.py` passes on all four faces of each font, and `tools/fonts.py check` rebuilds
  each font equal from its record.
- `tools/build/mark_sheet.py` with the Office face, the new draft and the draft of `main` shows
  the end of ayah with a mark and digits, and lam, lam and heh with marks, as the Office face
  draws them.

The prediction fails if a count falls outside its range, if a sample of the kinds that it says
are gone differs, or if an item other than the Arabic shaping changes its result.

### Result

The prediction held in every count.

- Sindar CF draft 11: 4,102 Arabic shaping samples differ, from 168,262. No sample of U+06DD with a
  mark before its digit differs. The rest are the three kinds that the prediction named: U+08BA
  with a mark before U+08BA (2,790), lam, lam and heh with three marks after the second lam (1,212),
  and 100 others. `GSUB` differs in 2,800,111 samples, from 2,964,271; `GPOS` keeps its count,
  since the samples of the number signs differed only in their glyphs.
- Curunír CF draft 5: 156,690 samples differ, from 186,946. No sample of lam, lam and heh with
  marks differs, with alef and alef before them too. The rest are marks without a letter (155,434)
  U+0674 with or without marks (1,246), and the presentation forms of shadda with another mark
  (U+FC5E to U+FC62, 10). Every sample that differs differed on `main` too.
  `GSUB` and `GPOS` differ in 30,256 fewer samples each.
- `sign_marks.py`: Sindar CF, no text with one or two digits differs, and with three digits 5,700
  of 15,200, fewer than the 6,935 whose text without the mark differs already; Curunír CF, none.
- Every other item keeps its result in both fonts. The device data differ only in the face digests
  of their headers.
- `outline_check.py` passes on all four faces of both fonts.
- `mark_sheet.py` with the Office face, the new draft and the draft of `main`, Regular and Bold:
  Sindar CF draws the end of ayah and U+0600 with a mark before small digits, as Segoe UI does,
  and Curunír CF joins lam, lam and heh with marks after either lam, after alef or alef and alef,
  as Courier New does.

## The change for cause 5

Arial and Times New Roman draw U+0674 with the glyph of hamza above (U+0654), a mark. They draw
17 pairs of marks as one glyph: hamza above with fatha, damma, sukun, fathatan or dammatan, hamza
below with kasra or kasratan, and shadda with fatha, damma, fathatan, dammatan or superscript
alef, in either order where the shaper keeps both. They place a third mark on that glyph, or that
glyph on the hamza, with a mark-on-mark anchor: U+0610 stands 200 units across and 590 up from
hamza with fathatan, and shadda with fathatan 15 back and 640 up from the hamza. The step shapes
one or two marks on a letter only, so it never saw a third mark on such a glyph, and the drafts
place the third mark where it stands on the letter alone, or at the origin after U+0674. The same
differs on any letter with those three marks, which the check does not sample.

`tools/build/arabic_observed.py`, with a test that fails without it:

- `joined_triples` and the phase "joined stacks": each basic letter with each pair of marks that
  the Office face draws as one glyph and each mark after the pair and before it. `record_stacks`
  keeps a text in which two of the marks gave one glyph, and each two neighbouring glyphs as a
  stacked pair, as two marks are kept. The pairs that keep one offset get a mark-on-mark anchor,
  measured on the draft as the others are.

On the cached observations of Arial Regular the phase shapes 6,318 texts of three marks on each of
42 letters, keeps 150,546 texts, and finds 1,220 pairs that keep one offset, 559 whose third mark
stands where it stands alone, and 8 that stand by letter. Times New Roman, Segoe UI and Courier
New also draw 16 or 17 pairs of marks as one glyph, so all four fonts are built again.

## Arimo CF draft 24, Tinos CF draft 19, Sindar CF draft 12 and Curunír CF draft 6

### Prediction, each against its Office font beside its draft on main

- Arimo CF and Tinos CF: Arabic shaping samples that differ, from 2,088 to between 700 and 900
  each. None of the 1,312 samples of U+0674 with two marks differs; the 776 with shadda in lam,
  lam and heh after alef stay.
- Sindar CF: from 4,102 to between 3,900 and 4,102.
- Curunír CF: from 156,690 to between 155,800 and 156,100. None of the 738 samples of U+0674 with
  two marks whose glyphs equal Courier New's differs.
- No font has a sample that differs and did not differ on `main`.
- `GSUB` keeps its count of differing samples in each font, and `GPOS` differs in fewer samples.
  `sign_marks.py` gives the counts of `main`. Every other item keeps its result.
- The device data, measured again, differ from the old only in the face digests of their headers.
- `outline_check.py` passes on all four faces of each font, and `tools/fonts.py check` rebuilds
  each font equal from its record.
- `tools/build/mark_sheet.py` shows U+0674 and beh with hamza, fathatan and U+0610, and with shadda
  and fathatan, as the Office face draws them.

The prediction fails if a count falls outside its range, if a sample of U+0674 with two marks that
it names differs, if a new sample differs, or if an item other than the Arabic shaping and `GPOS`
changes its result.

### Curunír CF draft 6, the prediction revised before its build

Courier New places marks without a letter by the same mark-on-mark anchors, also on a pair of
marks that it draws as one glyph: damma with shadda as one glyph, then U+0613 4 units back and 326
up from it. The drafts left that third mark at the origin. A model of the places of marks
without a letter, the first mark at the origin and each next mark at its stacked offset from the
one before it or else at the origin, gives Curunír CF draft 5's places in all 109,020 samples of
marks without a letter whose glyphs equal Courier New's. With the stacked pairs of the new phase
on Courier New's cached observations (822 more in each upright face), it gives Courier New's places
in all of them. So:

- Curunír CF: Arabic shaping samples that differ, from 156,690 to between 46,000 and 48,000. None
  of the 109,020 samples of marks without a letter whose glyphs equal Courier New's differs, nor
  the 738 of U+0674 with two marks. The samples of marks without a letter whose glyphs differ
  (46,414) stay.

The other clauses stand.

### Result, work in progress

The work was parked on 2026-11-29 before the rebuild checks, the sheets, the descriptions and the
pull request. The checks against the Office families gave:

- Arimo CF draft 24 and Tinos CF draft 19: 776 Arabic shaping samples differ in each, from 2,088;
  no sample of U+0674 with two marks differs, and the 776 with shadda in lam, lam and heh after
  alef stay. The prediction held.
- Sindar CF draft 12: 2,890, from 4,102. The prediction failed: its range began at 3,900. The 1,212
  samples of lam, lam and heh with three marks after the second lam went too, because Segoe UI
  draws shadda with superscript alef as one glyph and stacks the third mark on it.
- Curunír CF draft 6: 46,932, from 156,690, the count of the revised prediction. No sample of marks
  without a letter whose glyphs equal Courier New's differs, nor of U+0674 with two marks whose
  glyphs equal Courier New's.
- No font has a sample that differs and did not differ on `main`. `GSUB` keeps its count in each
  font, and `GPOS` differs in fewer samples. Every other item keeps its result. `sign_marks.py`
  gives the counts of `main`.
- `outline_check.py` passes on all four faces of each font.
- Mark sheets (`tools/build/mark_sheet.py`, Regular face) for Arimo CF draft 24, Tinos CF draft
  19, Sindar CF draft 12 and Curunír CF draft 6 were inspected visually: U+0674 with stacked
  marks, beh with three marks, lam-lam-heh with stacked marks, and marks without a letter stack
  cleanly on the Office places instead of colliding.

Predicted after rebasing onto `main` and updating the descriptions, check files, FONTLOG lines
and `BUILD.toml` records: all four faces' bytes stay unchanged, `tools/fonts.py check` rebuilds
all four fonts byte for byte from their records, and all local Rust and Python checks pass.

## The change for cause 3 (Celeborn CF measured Arabic marks)

Celeborn CF draft 24 kept `marks = "borrowed"` because running `--marks measured` on Calibri hit
two limits in `tools/build/arabic_observed.py`:

1. **Mark-on-mark subtable overflow.** Calibri has enough stacked mark pairs that one `MarkMarkPos`
   (`GPOS` lookup type 6) subtable overflows 64 KiB, and `fontTools` does not split lookup type 6.
   `set_gpos` now splits `mkmk` across chunks of at most `MOST_MKMK_MARKS = 8` second marks per
   extension lookup.
2. **Contextual mark alternates.** Calibri switches 88 marks (and several joined mark pairs) to
   alternate glyphs only after specific sets of letters (for example tall letters such as alef and
   lam for marks above, or deep-descender letters for marks below), while keeping the nominal mark
   glyph on most letters. Because `seen.mark_sequences` only saw the substituted glyphs, the old
   code emitted unconditional `ccmp` single substitutions and thousands of fake `mkseq` pair rules,
   breaking `MarkBasePos` on ordinary letters and growing the mark-move lookup to over 5 million
   sequences (179 MB). `arabic_observed.py` now keeps nominal marks intact in `ccmp`, emits
   contextual `calt` rules (`mark_alternate_lookup`) grouped by triggering base set, and skips
   trivial mark-alternate pairs in `mkseq`.

Both changes have unit tests in `tools/tests/test_arabic_observed.py`. On a Regular-face probe
against Calibri Regular, the mark-move lookup dropped from 5,021,020 sequences (179 MB) to 23,991
sequences (890 KB), the upright face stayed at 2.4 MB, and 7,988,207 of 8,323,738 mark samples
(96.0%) matched Calibri exactly.

## Celeborn CF draft 25

`fonts/celeborn-cf/recipe.toml` drops `marks = "borrowed"` (using the default measured marks) and
adds `"marks"` to `moves` so `vowel_marks.py` centers the Arabic vowel marks on Calibri's ink.

### Prediction, against Calibri beside Celeborn CF draft 24 on main

- Arabic shaping samples that differ (`--list Arab`, Regular and Bold together): from 23,254,517
  to between 500,000 and 3,500,000.
- `GPOS` differs in at least 19,000,000 fewer samples (from 29,494,509 on `main`). `GSUB` still
  differs.
- Every other item in `checks/celeborn-cf-6.27.1--calibri-6.27.toml` keeps its result
  (`hmtx.advanceWidth`, `kern`, `hhea.*`, `OS/2.*`, `post.*` stay equal; `cmap` keeps `missing =
  1428`), and the italic faces (`Italic`, `BoldItalic`) change in no item.
- Each upright face (`CelebornCF-Regular.ttf`, `CelebornCF-Bold.ttf`) is under 3.0 MB, and
  `tools/fonts.py size` passes.
- The device data, measured again, differ from draft 24 only in the face digests of their headers.
- `outline_check.py` passes on all four faces, and `tools/fonts.py check celeborn-cf` rebuilds
  every file equal from `BUILD.toml`.
- `tools/build/mark_sheet.py` (Regular and Bold) shows single and stacked Arabic marks (beh with
  fatha and shadda+fatha, alef with fatha, shadda+fatha and fatha+damma, reh with kasra and
  kasra+kasratan) standing at Calibri's places.

The prediction fails if a count falls outside its range, if an upright face exceeds 3.0 MB, or if
an item other than `GSUB`, `GPOS` and glyph ink bounds (`glyf.*`) changes its result.

### Result for Celeborn CF draft 25

The prediction held in every clause.

- Arabic shaping samples that differ (`--list Arab`, Regular and Bold together): **856,189**, down
  from **23,254,517** on `main` (a 96.3% reduction, inside the predicted 500,000 to 3,500,000
  range).
- `GPOS` differs in **6,948,147** samples, down from **29,494,509** (**22,546,362** fewer
  differing samples, largest difference down from 5,677 to 2,155). `GSUB` differs in **5,744,589**
  samples (from 5,958,897), and `GPOS.kern` largest difference dropped from 3,060 to 865.
- Every other item in `checks/celeborn-cf-6.27.1--calibri-6.27.toml` kept its result, and the
  italic faces changed in no item.
- Face sizes: `CelebornCF-Regular.ttf` is 2,825,152 bytes (2.83 MB) and `CelebornCF-Bold.ttf` is
  2,880,740 bytes (2.88 MB), both under 3.0 MB; total across all four faces is 8,127,928 bytes.
- Device data differed from draft 24 only in the four `# face` header digests.
- `outline_check.py` passed on all four faces (including 70 moved Arabic vowel marks in each
  upright face).
- `tools/build/mark_sheet.py` (Regular and Bold, comparing Calibri, Celeborn CF draft 25 and
  draft 24) was inspected visually: single marks (`beh+fatha`, `beh+kasra`, `beh+damma`,
  `alef+fatha`, `reh+kasra`), stacked marks (`alef+fatha+damma`, `beh+shadda+fatha`,
  `alef+shadda+fatha`, `reh+kasra+kasratan`) and `alef+lam+lam+shadda+fatha+heh` sit on Calibri's
  places in both upright faces.
