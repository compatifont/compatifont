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

## Result

Draft 21 against Calibri 6.27, with the numbers of draft 20:

| Item | Draft 20 | Draft 21 |
| --- | ---: | ---: |
| Arabic samples that differ | 23,259,068 | 23,254,517 |
| `GSUB`, differing samples | 5,962,522 | 5,958,897 |
| `GPOS`, differing samples | 29,496,204 | 29,494,509 |
| `GPOS.kern`, differing pairs | 12,722 | 12,681 |
| `kern`, differing pairs | 1,144 | equal |
| `cmap`, characters missing | 1,460 | 1,428 |
| `glyf.xMin`, differing glyphs | 11,346 | 11,375 |
| `glyf.xMax`, differing glyphs | 11,772 | 11,803 |
| `post.italicAngle` | differs | equal |

Draft 21 was built first on the `main` of the prediction and then again on a `main` that had gained
the build's own italic angle of the Office face. The second build's Regular and Bold faces equal the
first's byte for byte; its Italic and Bold Italic faces take Calibri's italic angle, −11 degrees
where the first build had −7. The numbers here are those of the second build.

4,551 samples left the list, and no sample joined it. The samples of letters only, by their
cause in draft 20:

| Cause | Left, Regular | Left, Bold | Stayed, Regular | Stayed, Bold |
| --- | ---: | ---: | ---: | ---: |
| Contextual alternate at the start or end | 2,267 | 2,267 | 0 | 0 |
| Contextual alternate in the middle | 5 | 5 | 32 | 32 |
| Lam with alef kept apart | 1 | 2 | 0 | 0 |
| Body with the dots apart | 0 | 0 | 3,414 | 3,414 |
| Ligature kept apart | 0 | 0 | 49 | 51 |
| Other | 0 | 0 | 49 | 49 |

The two samples with marks that left the list in each face are reh with a dot below, and reh with
a dot below and a dot above, each with the empty centre low stop.

The prediction against this result:

- Held: every one of the 2,267 samples with an alternate at an edge, in each face, no longer
  differs; the lam-alef samples left the list; the bodies with the dots apart and the ligatures
  kept apart stayed; no sample joined the list, with marks or without; `GSUB`, `GPOS` and
  `GPOS.kern` fell; the level stays "widths".
- Failed: "every other item keeps its result" and "`glyf.xMin` and `glyf.xMax` each change by
  fewer than 20 glyphs". Draft 20 was built before about 50 commits of the build tools on `main`,
  and the prediction counted only the change of the Arabic step. Two of those commits change other
  items. The first gives a base a character map beyond U+FFFF, so the faces map 8 more characters
  (U+10783, U+1078E, U+107A5, U+1DF00 to U+1DF04), drawn from Noto Sans at its factor; the
  description no longer lists them as not covered. The second gives a character that
  the base lacks the glyph of the character whose Calibri glyph it shares, so U+2010 and U+00AD
  take the hyphen, and every pair of the `kern` table now equals Calibri's. The 32 new glyphs of
  the 8 characters in the 4 faces make 30 more differing glyphs in each box item. Of the glyphs that
  both drafts map, 1 more matches `xMin` (U+1FBE, Bold) and 1 fewer matches `xMax` (U+02C9,
  Regular, which now draws the macron). The Italic and Bold Italic faces change for the same
  reasons; they have no Arabic glyphs. A third commit, which `main` gained after the first build,
  makes `post.italicAngle` equal.

The alternates lookup grows from 642 to 1,010 rules, and the Regular face from 1,992,568 to
2,046,048 bytes.

Beyond the check: its samples hold no space and no ligature before a pair of letters. Each of the
2,268 pairs of letters that left the list in the Regular face was shaped again after or before a
space, a period, alef, and lam with alef. No pair that draft 20 shaped as Calibri differs in draft
21:

| Context | Fixed | Still differs |
| --- | ---: | ---: |
| After a space | 1,636 | 585 |
| Before a space | 2,051 | 193 |
| After a period | 2,268 | 0 |
| Before a period | 2,075 | 193 |
| After alef | 2,221 | 0 |
| After lam with alef | 744 | 1,524 |

- After lam with alef, 822 pairs differ only in their kerning against the ligature, and 702 in
  their glyphs. The pair follows the ligature's glyph, which the step does not observe before a
  pair, so the rule for the start of a run applies where Calibri takes another form.
- Beside a space or a period, every difference is kerning. Calibri kerns a space before the
  alternates at a pair's start by −200 units, in all 585 pairs that differ, each of a letter
  beyond U+064A. It kerns the alternates at a pair's end by −50 units against a space or a period
  after them, in 193 pairs.

These are the next change of the Arabic step.

Checks:

- `outline_check.py` passes on all four faces.
- `arabic_view.py` (Calibri, draft 20 and draft 21 one above the other), a sheet of 24 seeded
  samples that left the list and of longer generated sequences in the same three faces, the glyph
  sheets of the Regular and Bold faces, and the cover were looked at.
- `tools/fonts.py check celeborn-cf`: the files are equal, rebuilt from the record.
- `compatifont validate .` and `verify` pass, with the repository's Rust and Python checks.
