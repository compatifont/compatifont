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
