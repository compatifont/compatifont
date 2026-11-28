# Sindar CF's italic faces

Sindar CF's first draft has a Regular and a Bold face only, as its base Selawik has no italic faces.
A program then slants the upright faces for italic text and keeps their advances, while Segoe UI's
Italic and Bold Italic have other advances than its upright faces, so italic text breaks its lines
in other places. The watch asked on 2026-11-28 for the two italic faces, built as Comic Relief CF's
are: the Regular and the Bold slanted by one measured shear, at Segoe UI Italic's and Bold Italic's
advances, kerning and line values. The owner approved it ("yes B can do that"), and `AGENTS.md`
names Sindar CF in the exception for a base without the italic styles of its closed font.

## Segoe UI's italic faces

The target's Segoe UI 5.71 has four faces. Its Italic and Bold Italic map 2,917 characters each, all
of which the upright faces map too (the upright faces map about 3,995). Of the 2,917, the advance
differs from the upright face's in 1,755 (Italic) and 1,867 (Bold Italic). The line values
(`hhea` and `usWin`) are the upright faces' values. Both italic faces have `kern`, `GPOS`, `hdmx`,
`LTSH`, `VDMX` and `gasp`, `post.italicAngle` -12 and the caret rise 2048 and run 435.

## The angle

Segoe UI's italic faces are true italics, with shapes of their own, so no angle fits their ink as
closely as it fits Comic Sans MS's. `tools/slant_angle.py` on the upright and italic faces of each
weight, from 0 to 15 degrees by half a degree and from 11.5 to 12.5 by a tenth:

| Angle | Italic: median | Italic: within 2 units | Bold Italic: median | Bold Italic: within 2 units |
| ---: | ---: | ---: | ---: | ---: |
| 11 | 18.5 | 217 | 18.1 | 262 |
| 11.8 | 10.9 | 512 | 11.4 | 592 |
| 11.9 | 10.8 | 758 | 10.9 | 743 |
| 12 | 11.4 | 734 | 11.7 | 798 |
| 12.1 | 12.0 | 598 | 12.9 | 639 |
| 13 | 25.1 | 173 | 24.6 | 175 |

Of 2,889 glyphs with ink in both faces. The smallest median is at 11.9 degrees in both weights, 0.6
and 0.8 units below 12; at 12 the Bold Italic has the most glyphs within 2 units. The difference
between 11.9 and 12 is far below the spread of the measure, so the two are a tie, and the recipe
takes 12: the angle that Segoe UI declares, whose `post.italicAngle` and caret slope then equal
Segoe UI's.

## Characters

The italic faces keep Segoe UI Italic's character coverage, as the upright faces keep the upright
faces'. Selawik gives 348 of the 2,917 characters. The rest come from the borrowed fonts of the
upright faces, in the same order: Noto Sans from its own Italic and Bold Italic faces, and the Noto
fonts of symbols from their one face, upright, as Intos CF's italic faces take them. Each factor is
the median of `tools/borrowed_scale.py` over the characters that the font gives:

| Font | Characters | Italic factor | Bold Italic factor | Regular and Bold factors |
| --- | ---: | ---: | ---: | --- |
| Noto Sans | 2,176 | 0.964 | 0.966 | 0.964, 0.965 |
| Noto Sans Symbols | 17 | 1.398 | 1.398 | 0.986, 0.984 |
| Noto Sans Symbols 2 | 21 | 0.935 | 0.944 | 0.935, 0.944 |
| Noto Sans Math | 17 | 0.943 | 0.975 | 0.981, 1.013 |

Noto Sans Symbols gives the italic faces five arrows, the sharp sign and the negative circled
digits, which Segoe UI draws about 1.4 times as tall as Noto Sans Symbols does. In the upright
faces it gives 37 characters, among them these 17 (1.398 is the upper quartile there), and their
median is 0.986. So these 17 characters stand about 1.4 times as tall in the italic faces as in
the upright faces, where they are smaller than Segoe UI's.

No font gives the other 338 characters. Two of them, U+1CBB and U+1CBC, have empty glyphs in Segoe
UI, which the build fills with empty glyphs, as in the upright faces; the other 336 stay unmapped.
All but two of these are unmapped in the upright faces too (Armenian, Georgian, Lisu, Coptic and
others). The two new ones are U+10FB and U+20C0: Noto Sans maps them in its Regular and Bold faces
only, so the italic faces need two new `not_covered` characters in the description.

## Prediction of draft 2

Written before the recipe changes and the build. The draft is built with draft 1's time, so the
upright faces keep the faces that their device data measured.

| Item | Predicted result | Rejected when |
| --- | --- | --- |
| the Regular and Bold faces, and their device data | equal to draft 1's, byte for byte | a byte differs |
| `hmtx.advanceWidth` | equal in every shared place of the four faces | any shared character's advance differs |
| the line values and the other `hhea`, `OS/2` and `post` values that `open_draft.py` takes | equal | another value differs |
| `post.italicAngle`, `hhea.caretSlopeRise` and `caretSlopeRun` of the italic faces | -12, 2048 and 435, equal to Segoe UI's | another value |
| `gasp`, `hdmx`, `LTSH`, `VDMX` | equal | differs |
| `kern` and `GPOS.kern` | equal in every compared pair | a pair differs |
| `MATH`, `vhea`, `vmtx`, `VORG` | absent | either face has one |
| `cmap` | subset: 1,287 missing characters in each upright face and 336 in each italic face, 3,246 in all | another result or count |
| `glyf` boxes, `GSUB`, `GPOS` | differ | equal |
| the outline check, `--slant 12` for the italic faces | passes in all four faces | a glyph fails |

The level of the whole font is then "widths". The glyph sheets of the italic faces are looked at
for glyphs that the moves toward Segoe UI's ink put in a wrong place: Segoe UI's italic shapes
differ from slanted upright shapes more than Comic Sans MS's do.

## Result of draft 2

Draft 2 reaches the level "widths" against Segoe UI 5.71 in all four faces. Every predicted item
held, save one that the prediction did not name:

- The Regular and Bold faces and their device data are equal to draft 1's byte for byte, and so is
  the cover; the measure wrote device data for the italic faces only.
- `hmtx.advanceWidth` is equal in all 10,577 shared places; `kern` in all 31,056 compared pairs and
  `GPOS.kern` in all 12,879; `hdmx`, `LTSH`, `VDMX` and `gasp` are equal, and so are the line
  values and `post.italicAngle`. The italic faces have the caret rise 2048 and run 435, as Segoe
  UI's have.
- `MATH`, `vhea`, `vmtx` and `VORG` are absent. `cmap` is a subset with the 3,246 predicted missing
  characters; the two new ones, U+10FB and U+20C0, are the description's two new `not_covered`
  entries, and no character is left uncovered. The `glyf` boxes, `GSUB` and `GPOS` differ.
- Not predicted: `OS/2.ulCodePageRange` differs in the two italic faces. Segoe UI's italic faces set
  bits of the second code page range (the OEM code pages), which its upright faces leave empty, and
  `open_draft.py` takes the first range only, so the italic faces keep Selawik's empty second
  range. Arimo CF, Curunír CF and Tinos CF differ in this item for the same reason.

The outline check passes in all four faces, with `--slant 12` against Selawik's own upright files
for the italic faces; with `--slant 0` all 349 of the Italic's glyphs from Selawik fail.

The glyph sheets of the italic faces (page 1, the glyphs that moved most), pages of their borrowed
sheets and the cover were looked at. The largest moves follow Segoe UI's italic advances, which are
narrower than the upright ones (`o` 1,200 against 1,096 units, `M` 1,839 against 1,675), and put
the slanted glyph over Segoe UI's italic ink. Two things differ from Segoe UI:

- The 17 glyphs from Noto Sans Symbols. The plan's statement that they are smaller than Segoe UI's
  in the upright faces holds for the 11 negative circled digits only. At the italic faces' factor
  1.398 the digits match Segoe UI's size, but the five arrows are 1.43 times as long as Segoe UI's
  and the sharp sign 1.64 times as large; at the upright faces' 0.986 the arrows match and the
  digits stand at 0.7 of Segoe UI's size. One factor per font and style cannot fit both groups, and
  the median that the method takes matches the most glyphs, so the recipe keeps it.
- Zero-advance combining marks wider than Segoe UI's, and U+0336, which Selawik draws high where
  Segoe UI draws a stroke through the baseline, are not centered on Segoe UI's ink: 68 (Italic) and
  73 (Bold Italic) of about 106 marks are centered within 20 units, against 79 and 77 in the upright
  faces, which have the same offsets for the same marks.

## Draft 2 again, on the current main branch

While the italic faces were built, Arimo Narrow CF joined the main branch, with new steps: a
squeeze across in step 0, the Office face's width class and `OS/2` version, and a draft without the
layout tables that its Office font lacks. The draft is built again on it, with the same draft
number and time, so that its record names the main branch's trees. Predicted before that build:
the four faces, `src/files.rs`, `SHA256SUMS` and the cover are equal to the draft before byte for
byte, and only the record's inputs change. None of the new steps reaches this recipe: it has no
`squeeze`, Segoe UI's width class is already Selawik's (the check found `OS/2.usWidthClass` equal),
its `OS/2` tables are of version 2 or later, and it has `GSUB`, `GPOS` and `GDEF`.

This held: the four faces, `src/files.rs`, `SHA256SUMS` and the cover are the same, and of the
record only the inputs changed: the tree of `tools/build`, and the recipe and device data of Arimo
Narrow CF, which every record lists.
