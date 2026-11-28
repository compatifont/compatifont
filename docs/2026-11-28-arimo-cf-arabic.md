# Arimo CF's lam-alef ligatures and Arabic kerning

Draft 18 of Arimo CF took the Arabic that the build tools of `main` give, as decided in #23 (issue
#17). Its check against Arial 7.06 fixed 80 Arabic shaping samples of draft 17 and broke 11
two-letter samples: each a lam, or a letter of the lam group, with an alef, which now shapes to
another count of glyphs than Arial's. `GPOS.kern` went from equal to 11 differing pairs, all
Arabic. The search for the commit of that change stopped after 13 of 33 commits. On 2026-11-28 the
watch asked lane B to finish the search, then to make the 11 lam-alef pairs match Arial's glyph
count and the 11 Arabic `GPOS.kern` pairs match.

## The commit search

`tools/build/tool_commits.py` ran the Arabic step of each commit of `tools/build` from `81573ae`
to `8aed5df` (the tools of draft 18's record) on Arimo CF's step-2 faces, built with the tools of
`main` at `796e53f`, and compared each result with the previous one. Those faces differ from draft
18's step-2 faces only in their character map: since `4e22000`, step 1 gives the faces Arial's 94
characters beyond U+FFFF, which draft 18 added in step 4.

The run of `f77c95c` alone took more than 30 minutes and 11 GB without ending, where the later
commits take about 35 seconds, as the next commits made the step faster. So the commits from
`f77c95c` to `3bf646a` ran as one step:

| Commits | Regular: glyphs | Regular: samples | Bold: glyphs | Bold: samples |
| --- | ---: | ---: | ---: | ---: |
| `f77c95c` to `3bf646a` | 4 | 140 | 4 | 140 |
| `ab997c1` | 3 | 140 | 3 | 140 |
| `111014f` | 0 | 0 | 0 | 0 |
| `1d15958` | 25 | 152 | 25 | 152 |
| `e1ca976`, `fe4d178`, `48f718b`, `f3dad08` | 0 | 0 | 0 | 0 |
| `103f5d1` | 20 | 149 | 9 | 154 |
| `839043c` | 0 | 0 | 0 | 0 |

"Glyphs" are the glyphs reached through `GSUB` that draw otherwise than after the previous commit,
and "samples" the samples of `shaping_compare.py` that shape otherwise; the other commits up to
`8aed5df` leave the step's files unchanged.

These counts compare drafts with each other. To find the change against Arial, each sample that
draft 18 fixed or broke was shaped with each commit's face: a fixed sample counts at the first
commit from which it shapes as at the end, a broken lam-alef pair at the first commit where its
glyph count leaves Arial's.

- `103f5d1` (Arabic shapes wider than the closed font's room overlap in their join or take the
  plain form) makes the whole change: in each face, all 40 fixed words, and the broken lam-alef
  pairs, 1 in the Regular face and 10 in the Bold face.
- `ab997c1`, the candidate that the issue named, changes no sample of the 80 or the 11.
- The 80 fixed samples are words of 5 and 6 characters, alef and two lams before marks; none holds
  a lam-alef pair.

## Why the lam-alef pairs break

Arial joins lam with each alef into one glyph by `rlig`, the ligatures that the script requires.
Since `103f5d1`, the Arabic step keeps the two letters of a two-letter ligature apart, at the
ligature's advance with a pair position, when the base's ink of the cluster is wider than the
Office ligature's ink by more than 10 units. Mirza draws the hamza and the maddah as marks over its
lam-alef body, and they reach past the body, so its ink is wider than Arial's ligature:

| Lam with | Regular, alone | Regular, after a joining letter | Bold, alone | Bold, after a joining letter |
| --- | ---: | ---: | ---: | ---: |
| alef (U+0627) | -121 | -52 | +2 | +112 |
| alef with maddah (U+0622) | +273 | +367 | +300 | +418 |
| alef with hamza above (U+0623) | +62 | +159 | +235 | +345 |
| alef with hamza below (U+0625) | +102 | +171 | +231 | +341 |
| alef wasla (U+0671) | +48 | +126 | +233 | +351 |

Units of Arial's em of 2048, Mirza's ink with its marks less Arial's, measured with HarfBuzz. Which
pairs the step finds wide also depends on the texts in which it sees each ligature.

Kept apart, the pair is the lam's initial or medial form joined to the alef's final form: a lam and
an alef without their ligature, which Arabic writing does not use. HarfBuzz then gives two glyphs
where Arial gives one, and the pair position on the two presentation forms is a `kern` pair that
Arial does not have: the 11 `GPOS.kern` pairs are these (U+FEDF and U+FEE0 before U+FE82, U+FE84,
U+FE88, U+FE8E and U+FB51).

## The change

`kept_apart` in `tools/build/arabic_observed.py` keeps the letters of a wide two-letter ligature
apart as before, except a ligature of `rlig`. That one stays one glyph, as Arial draws it, and
`placement` puts its ink as for a wider letter: the free side's ink where Arial's glyph has it, and
the rest reaching over the joining side, where it meets the joining stroke of the letter before;
alone, the ink stands in the middle of Arial's ink. Nothing is scaled. The other two-letter
ligatures, and the alternates, keep the rules of `103f5d1`.

## Draft 19

The recipe does not change. The step-4 faces change: the Regular and Bold faces by the lam-alef
glyphs, and all four faces by `OS/2.usLastCharIndex`, 65535 since `4e22000` (65533 in draft 18,
65532 in Arial; the check does not compare it). So the device data are measured again, with
F-Office's `xtask` at `39097fcc` (draft 18's were measured at `3063d7c4`).

### Prediction, against Arial 7.06, beside draft 18

- `GPOS.kern`: 0 of 42,530 pairs differ (11 in draft 18), `"GPOS.kern" = "equal"` in the
  whole-font entry and for Arabic.
- The 11 lam-alef samples shape as Arial's and leave the list of `compatifont check --list Arab`,
  as in draft 17.
- No sample that draft 18 shapes as Arial differs in draft 19, so the 80 samples that draft 18
  fixed stay fixed.
- Differing Arabic samples: at most 360,032 (360,043); `GSUB`: at most 5,528,568 differing samples
  (5,528,579); `GPOS`: at most 6,206,556 (6,206,567). Each falls by 11 or, where a longer word
  with a lam-alef pair now shapes as Arial's, by more.
- The Regular face gains at most 10 glyphs and the Bold face at most 25 (5,785 and 5,767).
  `glyf.xMin` and `glyf.xMax` change by at most 40 differing glyphs each (10,969 and 11,964).
- Every other item and entry is unchanged: the advances, the line values, `kern`, the device
  tables and the entries of Latin, Cyrillic, Greek and the common characters.
- The Italic and Bold Italic faces equal draft 18's but for `OS/2.usLastCharIndex` and the
  `head` checksum; their device data equal draft 18's values.
- `outline_check.py` passes on all four faces, and `tools/fonts.py check arimo-cf` rebuilds the
  faces equal from the record.

The prediction fails if a `GPOS.kern` pair still differs, if a lam-alef sample stays in the list,
or if a sample that draft 18 shapes as Arial differs.

### Result

Every predicted item held, save one count: the check now compares 42,519 `GPOS.kern` pairs, not
42,530, as the 11 pairs are kerned in neither face.

| Item, against Arial 7.06 | Draft 18 | Draft 19 |
| --- | ---: | ---: |
| `GPOS.kern`, differing pairs | 11 of 42,530 | 0 of 42,519 |
| Arabic shaping samples that differ (`--list Arab`) | 360,043 | 360,032 |
| `GSUB`, differing samples | 5,528,579 | 5,528,568 |
| `GPOS`, differing samples | 6,206,567 | 6,206,556 |
| `glyf.xMin`, `glyf.xMax`, differing glyphs | 10,969, 11,964 | 10,969, 11,964 |
| Glyphs, Regular and Bold | 5,785, 5,767 | 5,786, 5,786 |

- The 11 samples that left the list are the 11 lam-alef pairs; no sample joined it, so the 80
  samples that draft 18 fixed stay fixed. The whole-font entry has `"GPOS.kern" = "equal"`; every
  other item is unchanged, at the level "widths".
- The Regular face gained 1 glyph and the Bold face 19, the lam-alef ligatures, so both have
  draft 17's count again.
- The Italic and Bold Italic faces differ from draft 18's only in `OS/2.usLastCharIndex` and the
  `head` checksum, and the device data measured at `39097fcc` equal draft 18's in all four faces,
  save `hdmx` of the Regular and Bold faces, which lists widths by glyph and so moves with the new
  glyphs.
- `outline_check.py` passes on all four faces: every Arabic glyph is Mirza's at the face's one
  rise, with the listed hamza and vowel mark moves, and the two characters from Inter at 1.0.
- `arabic_view.py` at 48 pixels per em shows Arial, draft 18 and draft 19 one above the other: in
  draft 18, lam and alef stand as two joined letters; in draft 19 they are one ligature, as in
  Arial, in both weights, with the hamza and maddah over the alef and the joining stroke of the
  medial forms. The glyph sheets of the Regular and Bold faces show the ligatures whole and
  unscaled; the maddah of the Regular face's isolated lam-alef with maddah reaches over its left
  side.
- `tools/fonts.py check arimo-cf` rebuilds the 16 files equal from the record.

## Draft 19 again, on the current main

After Caladea CF, Caladea Math CF, Gelasio CF, Intos CF and Curunír CF joined `main`, the branch
was rebased; `main` changed `tools/build` (a shared reader of faces, the borrowed and math steps,
the outline check), and the record must name trees of its history. Prediction: the build with the
same command gives the four faces equal byte for byte, so the device data still fit, and only the
record's input trees change.

Result: the prediction held. The four faces are equal byte for byte, and the record names the
trees of the current main.
