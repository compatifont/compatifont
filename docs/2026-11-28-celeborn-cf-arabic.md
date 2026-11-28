# Celeborn CF's Arabic against Calibri

Celeborn CF's Arabic comes from Mirza at Calibri's advances, forms and joining, with Mirza's own
places of the marks. This note records what its check against Calibri 6.27 showed, the cause of
the differences that the build can remove, and the prediction for the next draft.

## The check of draft 20

`compatifont check --list Arab` lists 23,259,068 Arabic shaping samples that differ, in the
Regular and Bold faces together. Almost all of them hold marks: sequences of two to four marks,
alone or on a letter, whose marks stand where Mirza places them, as the recipe says. Those wait
for the work on the vowel marks. 5,817 samples of the Regular face and 5,820 of the Bold face hold
letters only. Each was shaped in both faces with HarfBuzz and sorted by its cause:

| Cause | Regular | Bold |
| --- | ---: | ---: |
| Calibri's contextual alternate at the sample's start or end | 2,267 | 2,267 |
| Calibri's contextual alternate in the middle of three letters beyond U+064A | 37 | 37 |
| Calibri draws two letters as one body with the dots apart | 3,414 | 3,414 |
| A two-letter ligature that the draft keeps apart, as Mirza's ink is wider | 49 | 51 |
| Lam with alef kept apart | 1 | 2 |
| Other: kerning and the offsets of presentation forms | 49 | 49 |

- A body with the dots apart is a different count of glyphs, so the check cannot compare its
  places. The draft keeps the two letters at the body's advance. That stays as it is.
- Draft 20 was built before #41, so its lam with alef, with hamza or maddah, is still two glyphs.
  A build with the current tools draws it as one glyph.
- The other differing items: `GPOS.kern` (12,722 Arabic pairs), the glyph boxes, and the 136
  Arabic characters that Mirza lacks (listed in the description). The `kern` table's 1,144
  differing pairs are Latin, Cyrillic and Greek; they have differed since the first draft.

## The cause of the alternates

The Arabic step built an alternate only where a text showed a glyph before and after it: a
chained rule needs both. A rule without the glyph before would also apply where a glyph stands
before, so the step built none. Calibri takes many alternates where no letter stands before or
after, at the start or the end of a run. Examples, with the advances of Calibri's Regular face:

- Beh before seen: Calibri's initial beh is 507 units wide; draft 20 keeps its plain initial beh,
  502.
- Keheh before alef: Calibri's initial keheh is 732; draft 20's is 957.
- Heh after hamza, at the end of a run: Calibri draws heh with the glyph of U+06D5, 710; draft
  20's isolated heh is 1,316.

Between spaces, draft 20 takes these alternates for the letters U+0621 to U+064A only, as the
step observed only those letters after and before a space. The other letters, such as the
Persian and Urdu keheh, take Calibri's alternates only beside a tatweel. Beside punctuation, no
letter takes them.

## The change

- The step records an alternate at a text's first or last glyph, with no glyph before or after,
  and the contexts in its middle in which the face keeps a glyph.
- Each pair of letters with an alternate at its start is observed again after each letter that
  leaves the first letter's form, and each pair with one at its end, before each such letter.
  These texts show where Calibri takes another alternate or keeps the glyph, and the kerning
  beside the alternates. In Calibri this adds about 854,000 texts to about 79,000 pairs.
- An alternate at a run's start gives a rule without a glyph before, and one at a run's end a
  rule without a glyph after. These come last. Before them, each observed context in which
  Calibri keeps the glyph has a rule that keeps it. A rule with a glyph before and after still
  comes first.
- An alternate joins on the sides where the form that it stands for joins. Before, its sides came
  from tatweels in its text, which a text of letters alone does not show.

Arial and Times New Roman have no Arabic contextual alternates, so Arimo CF and Tinos CF do not
change at their next build.

## Prediction for draft 21

Draft 21 is built with the tools of `main` and this change. Against Calibri 6.27, compared with
draft 20:

- Of the 2,267 samples with an alternate at an edge, at least 2,040 (90 %) in each face no longer
  differ.
- The lam-alef samples leave the list: 1 in the Regular face, 2 in the Bold face.
- The samples of a body with the dots apart and of a ligature kept apart stay in the list.
- No sample without marks that draft 20 shapes as Calibri differs.
- The count of differing samples with marks is no higher than draft 20's.
- `GSUB` and `GPOS` have fewer differing samples than draft 20's 5,962,522 and 29,496,204.
- `GPOS.kern` has no more than 12,722 differing pairs.
- `glyf.xMin` and `glyf.xMax` each change by fewer than 20 glyphs.
- Every other item keeps its result, the Italic and Bold Italic faces change in no item, and
  the level stays "widths".
- `outline_check.py` passes on all four faces, and `tools/fonts.py check celeborn-cf` rebuilds the
  faces equal from the record.

The prediction fails if fewer than 2,040 of the edge samples are fixed in a face, if a sample
without marks that draft 20 shapes as Calibri differs, or if an item other than the Arabic
shaping, `GPOS.kern` and the glyph boxes changes its result.
