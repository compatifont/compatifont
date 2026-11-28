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

- `combined_places`: a ligature whose variants with marks give one Office glyph after whichever
  component the marks stand also takes that glyph, by a context rule, for marks at two or more of
  those places at once, with each count of marks seen at each place. A place where the marks keep
  the letters apart, such as after alef, takes no rule, as before.
- `skips_marks`: a number sign's rule skips marks when the Office face gives its digits the same
  glyphs with each mark after the sign, and the first mark before each digit. The places of the
  digits stay with a rule that does not skip marks, as in the Office faces.

## Arimo CF draft 20 and Tinos CF draft 18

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
