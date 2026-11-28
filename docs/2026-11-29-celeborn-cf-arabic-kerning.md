# Celeborn CF's Arabic alternates beside spaces, punctuation and lam with alef

Draft 21 of Celeborn CF takes Calibri's contextual alternates at the start and the end of a run.
The check against Calibri 6.27 no longer lists a sample with one of them, but its samples hold no
space, no punctuation and no ligature before a pair of letters. This note records how draft 21
shapes the alternates in those places, the cause of the differences, and the prediction for the
next draft.

## The measure

Each pair of Arabic letters (category Lo, U+0620 to U+06FF, U+0750 to U+077F and U+08A0 to
U+08FF, mapped by both faces) whose first or last glyph Calibri changes with `calt` and `rclt` on
is shaped with HarfBuzz, alone and in each context below. A pair matches when its glyph count,
clusters, advances and offsets equal Calibri's. A pair that does not match differs in kerning only
when it matches with `kern` off in both faces.

Calibri's Regular and Bold faces have 5,448 such pairs of 207 letters. Draft 21, Regular face (the
Bold face gives the same counts):

| Context | Match | Kerning only | Other |
| --- | ---: | ---: | ---: |
| Alone | 5,444 | 0 | 4 |
| After a space | 4,859 | 585 | 4 |
| Before a space | 5,246 | 198 | 4 |
| After a period | 5,444 | 0 | 4 |
| Before a period | 5,246 | 198 | 4 |
| After alef | 5,444 | 0 | 4 |
| After lam with alef | 850 | 3,892 | 706 |
| After lam with alef with madda | 850 | 3,878 | 720 |

Examples, in units of Calibri's Regular face:

- A space before keheh's alternate at the start of a pair is 200 units narrower.
- The alternates at the end of 198 pairs, such as dal with a ring after waw with hamza, are 50
  units narrower before a space or a period.
- Lam with alef before hamza is 140 units narrower. After lam with alef, 706 pairs differ in more
  than kerning.

## The cause

The Arabic step observes each letter beside each space and punctuation character, but only in the
letter's plain form. It sees an alternate beside a space only in texts of three characters, which
it makes for the letters U+0621 to U+064A. Since draft 21 it grows each pair with an alternate at
an edge by each letter that leaves the pair's edge letter in its form. Lam with alef is a ligature
of two letters, not one letter, so the step never puts it before such a pair. A rule for the
start of a run then applies after it, with no kerning against it.

## The change

Each pair with an alternate at its start is observed again after each space and punctuation
character that the step sets in an Arabic run, and after each ligature of letters that the face
draws as one glyph and whose last letter leaves the pair's first letter in its form. Each pair
with an alternate at its end is observed before the same characters and before each such
ligature whose first letter leaves the pair's last letter in its form. The step's records then
take the kerning beside the alternates and the contexts in which Calibri takes another alternate
or keeps the glyph. The build needs no change: it already spells a ligature's glyph and a space's
glyph in a rule or a kerning pair.

## Prediction for draft 22

Draft 22 is built with the tools of `main` and this change. Measured as above, for each of the
Regular and Bold faces, against draft 21:

- After a space: at least 556 (95 %) of the 585 pairs that differ in kerning only match.
- Before a space and before a period: at least 189 (95 %) of the 198 pairs of each match.
- After lam with alef, and after lam with alef with madda: at least 90 % of the pairs that do not
  match now match (4,139 of 4,598 for each).
- No pair that matches in draft 21 in a context differs in draft 22.

Against Calibri 6.27 with `compatifont check`:

- No Arabic sample joins the list.
- `GSUB` and `GPOS` have no more differing samples than draft 21's 5,958,897 and 29,494,509.
- `GPOS.kern` has no more than 12,681 differing pairs.
- Every other item keeps its result, and the level stays "widths".
- The Italic and Bold Italic faces, which have no Arabic, equal draft 21's byte for byte.
- `outline_check.py` passes on all four faces, and `tools/fonts.py check celeborn-cf` rebuilds the
  faces equal from the record.

The prediction fails if fewer pairs match than these counts in a context, if a pair that matches
in draft 21 differs, if an Arabic sample joins the check's list, or if an item other than the
Arabic shaping and `GPOS.kern` changes its result.

## Result of draft 22

Draft 22, built from this change, measured as above against draft 21 (the Regular and Bold faces
give the same counts):

| Context | Draft 21 match | Draft 22 match | Lost | Kerning only | Other |
| --- | ---: | ---: | ---: | ---: | ---: |
| After a space | 4,859 | 5,444 | 0 | 0 | 4 |
| Before a space | 5,246 | 5,308 | 136 | 136 | 4 |
| Before a period | 5,246 | 5,308 | 136 | 136 | 4 |
| After lam with alef | 850 | 4,987 | 0 | 457 | 4 |
| After lam with alef with madda | 850 | 4,987 | 0 | 443 | 18 |

"Lost" counts the pairs that match in draft 21 and differ in draft 22. The other contexts are
unchanged. The Italic and Bold Italic faces equal draft 21's byte for byte.

The prediction failed: 136 pairs that matched before a space or a period now differ, and after lam
with alef 4,137 pairs that differed now match, 2 fewer than the 4,139 predicted. Draft 22 was not
checked further and is not committed. Its two causes:

- Calibri puts the kerning of some pairs on their second glyph: after dal with a ring, the
  alternate of yeh barree at the end of a pair is 290 units narrower, also before a space. In the
  text of that pair grown by a space, the step gives a glyph's change to its pair with the next
  glyph, so it took the 290 units for the pair of the alternate and the space. Draft 22 then makes
  the alternate narrower before every space and period, also after waw with hamza, where Calibri
  does not: the 136 lost pairs, each ending in yeh barree or a letter drawn on it (U+06D2, U+06D3,
  U+077A, U+077B).
- The step sees the kerning of a text of letters only where the face draws no ligature in it, so
  it never sees lam with alef kerned against a plain letter after it, such as hamza, which Calibri
  sets 140 units closer. The growth of this change shows the ligature only before the alternates
  at a pair's start. Of the 457 pairs after lam with alef that still differ in kerning only, 455
  are of this kind: Calibri moves the ligature, and draft 22 does not.

## The second change

- In a text grown from a pair of letters, a glyph's change goes to its pair with the next glyph
  only by as much as the text cut before that next glyph takes away. A space or punctuation
  character keeps its whole change, as before, and so does a letter whose glyph the cut changes.
- In each text of letters in which the face draws a ligature, the step also sees the kerning and
  the alternates with the ligatures on, so that it sees lam with alef kerned against the letter
  after it, alone and before a tatweel.

## A further measure

Lam with each of alef, alef with madda, alef with hamza above and alef with hamza below, before
each of the 207 letters, shaped as above (828 texts): draft 21 shapes 368 as Calibri does, 398
differ in kerning only and 62 in more. Draft 22 gives 370, 396 and 62.

## Prediction for draft 23

Draft 23 is built with the tools of `main`, the first change and the second. For each of the
Regular and Bold faces, measured as above against draft 21 and draft 22:

- No pair or text that matches in draft 21 or in draft 22, in any context, differs.
- After a space: all 5,444 pairs that match in draft 22 still match.
- Before a space and before a period: the 136 pairs lost in draft 22 match again, so that at
  least 5,440 of the 5,448 pairs match in each.
- After lam with alef, and after lam with alef with madda: at least 90 % of the pairs that differ
  in kerning only in draft 22 now match (at least 412 of 457 and 399 of 443). A shaping of
  Calibri alone shows the same change of the ligature before the same glyph in a text of the
  step's letters phase for all of them.
- Lam with each alef before each letter: at least 90 % of the 398 texts that differ in kerning
  only in draft 21 match (at least 359), and no more than 62 differ in more than kerning.

Against Calibri 6.27 with `compatifont check`, the clauses for draft 22 hold unchanged: no
Arabic sample joins the list, `GSUB` and `GPOS` have no more differing samples than draft 21,
`GPOS.kern` has no more than 12,681 differing pairs, every other item keeps its result, the level
stays "widths", the Italic and Bold Italic faces equal draft 21's byte for byte, and the outline
check and the rebuild check pass.

## Result of draft 23

Draft 23, measured as above (the Regular and Bold faces give the same counts; the Regular face
also against draft 22):

| Context | Draft 21 match | Draft 23 match | Lost | Kerning only | Other |
| --- | ---: | ---: | ---: | ---: | ---: |
| Alone | 5,444 | 5,444 | 0 | 0 | 4 |
| After a space | 4,859 | 5,444 | 0 | 0 | 4 |
| Before a space | 5,246 | 5,444 | 0 | 0 | 4 |
| After a period | 5,444 | 5,444 | 0 | 0 | 4 |
| Before a period | 5,246 | 5,444 | 0 | 0 | 4 |
| After alef | 5,444 | 5,444 | 0 | 0 | 4 |
| After lam with alef | 850 | 5,432 | 0 | 12 | 4 |
| After lam with alef with madda | 850 | 5,421 | 0 | 12 | 15 |

No pair that matches in draft 21 or in draft 22 differs. After lam with alef, 445 more pairs
match than in draft 22, so at least 441 of the 457 that differed in kerning only; after lam with
alef with madda, 434 more, so at least 416 of 443. Of the 828 texts of lam with an alef before a letter, 738
match: 308 of the 398 that differed in kerning only in draft 21, all 62 that differed in more,
and the 368 that matched. The Italic and Bold Italic faces equal draft 21's byte for byte.

The prediction failed in one clause: 308 of the 398 texts match, not 359. The 90 others differ in
one place only: Calibri sets the letter after lam with alef, or with alef with hamza below, 15
units higher, by kerning. The step saw a kerning change of the advances and the x offsets only.
In texts of two letters, and of lam with alef before a letter alone or before a tatweel, Calibri
moves a glyph up or down by kerning only after lam with alef: 45 and 32 texts, all of which draft
23 places differently.

The pairs that still differ after lam with alef have other causes: Calibri does not narrow yeh
barree after dal with a ring when lam with alef stands before them, while draft 23 does (12
pairs), and after lam with alef with madda Calibri takes other alternates in 15 pairs.

Against Calibri 6.27 with `compatifont check`, draft 23 keeps draft 21's totals of Arabic samples
that differ (23,254,517), of `GSUB` (5,958,897) and of `GPOS` (29,494,509). `GPOS.kern` falls from
12,681 differing pairs to 8,937, of 3,130,320 compared (68 fewer than draft 21's 3,130,388). Every
other item keeps its result, and the level stays "widths". Draft 23 is not committed: the third
change follows.

## The third change

The step records what kerning adds to a glyph's y offset as well as to its advance and x offset,
and the build writes a pair's y offset where it is not zero.

## Prediction for draft 24

Draft 24 is built with the tools of `main` and the three changes. For each of the Regular and Bold
faces, measured as above against draft 23:

- No pair or text that matches in draft 23, in any context or measure, differs, and each context
  has at least draft 23's count of matching pairs.
- Of the 828 texts of lam with an alef before a letter, at least 81 (90 %) of the 90 that differ
  in kerning only match.
- Of the 77 texts in which Calibri moves a glyph up or down by kerning, at least 70 (90 %) match.

Against Calibri 6.27 with `compatifont check`: no Arabic sample joins the list of draft 23;
`GSUB`, `GPOS` and `GPOS.kern` have no more differing samples or pairs than draft 23's; every
other item keeps its result and the level stays "widths"; the Italic and Bold Italic faces equal
draft 21's byte for byte; and the outline check and the rebuild check pass.

## Result of draft 24

The prediction held in full, in the Regular and the Bold face:

- No pair or text that matches in draft 23 differs in draft 24, in any context or measure, and
  each context keeps draft 23's counts.
- All 90 texts of lam with an alef before a letter that differed in kerning only in draft 23
  match, so all 828 match.
- All 77 texts in which Calibri moves a glyph up or down by kerning match; none did in draft 23.
- Against Calibri 6.27, the list of Arabic samples that differ holds the same 23,254,517 samples
  as in draft 21 and draft 23: none joins it and none leaves it. `GSUB` (5,958,897), `GPOS`
  (29,494,509) and `GPOS.kern` (8,937 differing pairs) keep draft 23's counts. `GPOS.kern`
  compares 3,130,338 pairs of characters, 50 fewer than draft 21: the draft no longer kerns 50
  pairs that Calibri does not kern. Every other item keeps its result, and the level stays
  "widths".
- The Italic and Bold Italic faces equal draft 21's byte for byte, and `outline_check.py` passes
  on all four faces.

Draft 24 has 86 more glyphs than draft 21 in each of the Regular and Bold faces: the alternates
that Calibri takes after lam with alef and that the step now sees. Each is a glyph of Mirza at its
place, as the outline check shows, and 80 are copies of glyphs that draft 21 has.

From draft 21 to draft 24, against Calibri, for each of the Regular and Bold faces:

| Context | Draft 21 match | Draft 24 match |
| --- | ---: | ---: |
| After a space | 4,859 | 5,444 |
| Before a space | 5,246 | 5,444 |
| Before a period | 5,246 | 5,444 |
| After lam with alef | 850 | 5,432 |
| After lam with alef with madda | 850 | 5,421 |
| Lam with an alef before a letter (of 828) | 368 | 828 |

What still differs in these measures:

- In every context, the 4 pairs of heh goal before yeh barree and the letters drawn on it (U+06D2,
  U+06D3, U+077A, U+077B): Calibri sets each pair as one cluster of two glyphs, the second placed
  on the first, and the draft sets two letters.
- After lam with alef and after lam with alef with madda, the 12 pairs of dal with a ring, with a
  dot below and small tah, or with two dots and small tah (U+0689, U+068B, U+0759) before the same
  four letters differ in kerning only: Calibri narrows the yeh barree after such a dal only when
  no lam with alef stands before them, a kerning that depends on the glyph before the pair.
- After lam with alef with madda, 11 pairs of alef with madda before keheh, gaf and the letters
  drawn on them, in which Calibri takes other alternates.
