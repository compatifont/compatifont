# Comic Relief CF

The open font in the place of Comic Sans MS, built like Gelasio CF: each glyph an outline of an
open base, at Comic Sans MS's advances, kerning and line values. The watch asked for it on
2026-11-28, from the font plan that the owner approved that day ("ok sounds good do that").

## Name

Comic Relief reserves no font name (its license names none), so the font keeps the base's name with
CF, as Arimo CF and Gelasio CF do: Comic Relief CF, PostScript names `ComicReliefCF-...`.

## Bases

| Part | Base | License | Reserved font names |
| --- | --- | --- | --- |
| Latin, Greek, Cyrillic, digits, punctuation | Comic Relief 1.300 (loudifier/Comic-Relief), Regular and Bold | SIL Open Font License 1.1 | none |
| Superscript and subscript digits, currency signs and other signs that Comic Relief lacks | Noto Sans (notofonts/latin-greek-cyrillic), at one factor per style | SIL Open Font License 1.1 | none |

Comic Relief's maker states that it has Comic Sans MS's advances. Its check against the target's
Comic Sans MS 5.15 (`examples/comic-relief/checks/`), the first step of the plan, pairs its Regular
and Bold with Comic Sans MS's: the advances differ in 12 of the 1,166 places, 6 in each face, by
up to 183 units; `GPOS.kern` differs in all 16 compared pairs; the line values `hhea.ascender`,
`hhea.descender`, `OS/2.sTypoAscender`, `OS/2.sTypoDescender` and `OS/2.usWinDescent` differ; and
the device tables `hdmx`, `LTSH`, `VDMX` and `gasp` differ. The build takes all of these from Comic
Sans MS. Comic Relief has TrueType outlines at 2048 units per em, as Comic Sans MS has.

Comic Sans MS kerns in `GPOS` only, with no `kern` table, so the build takes its `GPOS` pair
lookups, as for Georgia and Segoe UI. Each of its four faces has `hdmx`, `LTSH`, `VDMX` and
`gasp`.

## Italic styles

Comic Sans MS has four faces and Comic Relief two, a Regular and a Bold. By the exception in
`AGENTS.md` for a base without the italic styles of its closed font, the Italic and the Bold Italic
take the Regular's and the Bold's outlines, slanted by one shear for the font and recorded in the
recipe (`slant` and `slanted` in its base), with no other change of shape; step 0 of the build
writes them (`tools/build/base_faces.py --slant`), and `tools/build/outline_check.py --slant`
checks each italic glyph against the upright base's own file.

The angle is 9 degrees, measured on the target's Comic Sans MS (`tools/slant_angle.py`). Its
italic faces keep the upright faces' advances in all 705 characters and their ink heights, and
their ink widths fit the upright glyphs slanted by 9 degrees best of the angles from 0 to 15
degrees by half a degree, and of those from 8.5 to 9.5 by a tenth: the median difference is 1.0
unit in the Italic and 0.9 in the Bold Italic, and 492 and 522 of the 703 glyphs with ink are
within 2 units. At 8.9 and 9.1 degrees the medians are 1.7 and 1.9 in the Italic and 1.7 and 1.8
in the Bold Italic. Comic Sans MS's `post.italicAngle` says 10 degrees, at which the median
difference is 15.5 units in both; the italic faces still take that value from Comic Sans MS with
its other values.

## Characters that Comic Relief lacks

Comic Sans MS maps 705 characters in each face, and Comic Relief 694, of which 111 are characters
that Comic Sans MS lacks (Vietnamese letters and combining marks among them); the build keeps
Comic Sans MS's character coverage, as for the other fonts. Of the 122 characters of each face
that Comic Relief lacks, Noto Sans gives 26: the hyphen U+2010, the one dot leader U+2024, the
superscript and subscript digits and the currency signs U+20B8 to U+20BE, at one factor per style,
the median over those characters of Comic Sans MS's ink height over Noto Sans's
(`tools/borrowed_scale.py`). The italic styles take Noto Sans's own italic faces:

| Style | Noto Sans face | Characters | Factor |
| --- | --- | ---: | ---: |
| Regular | Regular | 26 | 0.984 |
| Bold | Bold | 26 | 0.984 |
| Italic | Italic | 26 | 0.993 |
| Bold Italic | Bold Italic | 26 | 0.989 |

The other 96 characters of each face are Armenian, which no base draws; they stay unmapped, so
that a program draws them with another font, as Sindar CF leaves Segoe UI's Armenian.

## Prediction of the check of the first draft against Comic Sans MS

Written before the build, from the check of Comic Relief against the same Comic Sans MS files and
the checks of Gelasio CF and Sindar CF. The check pairs all four faces.

| Item | Predicted result | Rejected when |
| --- | --- | --- |
| `hmtx.advanceWidth` | equal | any shared character's advance differs |
| the line values of `hhea` and `OS/2`, and the other `OS/2` and `post` values that `open_draft.py` takes | equal | another value differs |
| `gasp`, `hdmx`, `LTSH`, `VDMX` | equal | differs |
| `kern` | absent | either side has one |
| `GPOS.kern` | equal | any compared pair differs |
| `MATH`, `vhea`, `vmtx`, `VORG` | absent | either face has one |
| `cmap` | subset, 384 missing characters, 96 in each face | another result or count |
| `glyf` boxes, `GSUB`, `GPOS` | differ | equal |

The level of the whole font is then "widths". The glyph sheets are looked at for glyphs that the
moves toward Comic Sans MS's ink put in a wrong place, in the italic faces most of all, whose
slanted glyphs are not Comic Sans MS's own italic outlines; the recipe starts with
`places = "closer"`, as Gelasio CF's and Sindar CF's do.

## Result of the first draft

Draft 1 reaches the level "widths" against Comic Sans MS 5.15, and every item of the table held:

- `hmtx.advanceWidth` is equal in all 2,436 places, and so are the line values and the other
  values that `open_draft.py` takes, and `gasp`, `hdmx`, `LTSH` and `VDMX`.
- `kern` is absent on both sides, and `GPOS.kern` is equal in all 32 compared pairs.
- `MATH`, `vhea`, `vmtx` and `VORG` are absent; `cmap` is a subset with the 384 predicted
  Armenian characters missing; the `glyf` boxes, `GSUB` and `GPOS` differ.

One statement of this plan was wrong: the italic faces do not take `post.italicAngle` from Comic
Sans MS. No step of the build sets it; each open font keeps its base's own angle, which is why
Gelasio CF, Celeborn CF and Tinos CF differ there. Here the base of the italic faces is the upright
Comic Relief slanted by step 0, which kept the upright faces' angle of 0 and their upright caret
(`hhea.caretSlopeRise` 2048, `caretSlopeRun` 0), so `post.italicAngle` differs from Comic Sans MS's
-10 and the angle that the faces declare is not the slant of their outlines.

Noto Sans gives the 26 predicted characters in each face. The outline check passes in all four
faces: each glyph from Comic Relief only moved sideways, in the italic faces after the slant of 9
degrees (`--slant 9` against Comic Relief's own upright files; with `--slant 0` all 700 of the
Italic's glyphs from the base fail, and at 8.9 degrees 696 do), and each borrowed glyph at its
style's factor. The step of `places = "closer"` put 35 (Regular), 25 (Bold), 7 (Italic) and 3
(Bold Italic) glyphs back at Comic Relief's place.

## Prediction of the second draft

Step 0 gives each face that it slants the angle of its slant, as each base's own faces carry
theirs: `post.italicAngle` -9 and the caret slope of 9 degrees, `hhea.caretSlopeRise` 2048 and
`caretSlopeRun` 324 (2048 times the tangent of 9 degrees, rounded). Nothing else of step 0
changes.

| Item | Predicted result | Rejected when |
| --- | --- | --- |
| the Regular and Bold faces | equal to draft 1's, byte for byte | a byte differs |
| `post.italicAngle` of the Italic and Bold Italic | -9 | another value |
| `hhea.caretSlopeRise` and `caretSlopeRun` of the Italic and Bold Italic | 2048 and 324 | other values |
| the check against Comic Sans MS | every item and count as in draft 1, `post.italicAngle` still differing (-9 against -10) | another item or count changes |
| the outlines of the Italic and Bold Italic | equal to draft 1's | a glyph differs |

## Result of the second draft

Every predicted item held. The Regular and Bold faces are equal to draft 1's byte for byte. The
Italic and Bold Italic have `post.italicAngle` -9 and the caret rise 2048 and run 324, draft 1's
outlines and advances, and new device data whose values are draft 1's: only the SHA-256 of the
measured faces changed. The check against Comic Sans MS has draft 1's items and counts; in
`post.italicAngle`, which differs in the two italic faces, the largest difference fell from 10
degrees to 1. The outline check passes in all four faces as in draft 1, and the step of
`places = "closer"` put back the same 35, 25, 7 and 3 glyphs.

The glyph sheets of the four faces (page 1, the glyphs that moved most), the borrowed sheet of the
Italic and the cover were looked at. The largest moves follow Comic Sans MS's own italic ink: its
italic fraction slash reaches 719 units left of the origin, where its upright one starts right of
it, and the moves put the slanted slash there. Three differences remain:

- Comic Sans MS keeps its six box-drawing characters upright in its italic faces, at the upright
  faces' ink, so that their lines join from row to row; the draft slants them with every other
  glyph, as the exception says.
- Noto Sans's subscript digits sit about 200 units, a tenth of an em, below Comic Sans MS's in all
  four faces (the median of their bottom edges), as borrowed glyphs only move sideways; its
  superscript digits sit 13 to 32 units higher.
- The tops of Noto Sans's seven currency signs lie about 90 to 116 units below Comic Sans MS's.

## The second draft again, on the current main branch

While this font was built, Caladea Math CF joined the main branch, with new build steps and a new
base, so the draft is built again on it, with the same draft number and time, and its record then
names the main branch's trees. Predicted before that build: the four faces, `src/files.rs`,
`SHA256SUMS` and the cover are equal to the draft before byte for byte, and only the record's
inputs change: the trees of `bases` and `tools/build`, and the recipe and device data of Caladea
Math CF, which every record lists. None of the new steps reaches this recipe: the `MATH` step runs
only for a recipe with `[math]`, and the format 12 `cmap` subtable only for an Office font that maps
a character beyond U+FFFF, which Comic Sans MS does not (its highest is U+FB17).

This held: the four faces, `src/files.rs`, `SHA256SUMS` and the cover are the same, and of the
record only the four predicted inputs changed.

## Gaps closed in draft 3

The watch gave lane C the gaps of this note on 2026-11-28: the Armenian, the box-drawing
characters upright in the italics as in Comic Sans MS, and the subscript digits that sit about a
tenth of an em low. Draft 3 closes the first two and the low currency signs. No open font that
the repository has, nor Comic Neue, draws the subscript digits at Comic Sans MS's height: their
bottom edges sit 130 to 375 units low at each font's own factor, or the font lacks them. Borrowed
glyphs move only sideways, so the subscripts stay as they are until the owner allows a move up.

### Plan and prediction of draft 3

Draft 3 adds four borrowed fonts and measures Noto Sans's factors again over the characters that
it still gives:

- "Comic Relief Regular" and "Comic Relief Bold", the base's own upright faces, give the six
  box-drawing characters U+2500, U+2502, U+250C, U+2510, U+2514 and U+2518 to the Italic and the
  Bold Italic, in place of the slanted glyphs that step 0 draws for them (`replaces`), at the
  base's own size, factor 1. `borrowed_scale.py` over these six against Comic Sans MS's italic
  faces measures 0.998 for the Regular and 0.969 for the Bold.
- Arimo gives the seven currency signs U+20B8 to U+20BE, from its own four faces. At Noto Sans's
  factors their tops sit 90 to 116 units low, because Noto Sans's one factor fits its digits and
  is too small for these signs. `borrowed_scale.py --fit` over the seven gives Arimo 1.100
  (Regular, height), 1.060 (Bold, width), 1.100 (Italic, height) and 1.005 (Bold Italic, width).
  At these factors Arimo's signs leave 0.475, 0.371, 0.481 and 0.362 of Comic Sans MS's ink
  unshared, where Noto Sans's leave 0.530, 0.455, 0.499 and 0.437 now.
- Noto Sans keeps the other 19 characters, and its factors, the median over these, become 0.963,
  0.980, 0.969 and 0.984, where they were 0.984, 0.984, 0.993 and 0.989.
- Noto Sans Armenian, after Noto Sans so that Noto Sans keeps U+2010, gives the Armenian. Its
  upright faces give the upright styles and the italic styles take them slanted by Comic Relief
  CF's one angle, 9 degrees. `borrowed_scale.py --fit` gives 1.046, 1.010, 1.031 and 0.997, each
  by the width, which leaves 0.532, 0.402, 0.513 and 0.406 unshared, against 0.609, 0.472, 0.607
  and 0.471 by the height. Noto Sans Armenian lacks U+058B and U+058C, which stay unmapped.

Written before the build:

| Item | Predicted result | Rejected when |
| --- | --- | --- |
| `cmap` in the check against Comic Sans MS | subset, 8 characters missing (U+058B and U+058C in each face), where 384 were | another count |
| the other items of the check | the results of draft 2 | another result |
| the changed glyphs | in each face the Armenian, the seven currency signs and Noto Sans's 19 glyphs, and in the Italic and Bold Italic the six box-drawing glyphs | another glyph changes |
| the unshared ink of the six box-drawing glyphs in the Italic and Bold Italic | falls from 0.460 and 0.728 to about the upright faces' 0.013 and 0.519 | it does not fall |
| the unshared ink of the currency signs and of Noto Sans's 19 glyphs | falls in each face | it rises in a face |
| `outline_check.py` | passes every glyph of the four faces | a glyph fails |
| the rebuild from the record | the same bytes | a byte differs |

### Result of draft 3

| Item | Result |
| --- | --- |
| `cmap` in the check against Comic Sans MS | holds: subset, 8 characters missing, U+058B and U+058C in each face |
| the other items of the check | rejected: three items changed, as written below |
| the changed glyphs | holds: in each face the 94 Armenian glyphs, the seven currency signs and Noto Sans's 19 glyphs, and in the Italic and Bold Italic the six box-drawing glyphs; no other glyph |
| the unshared ink of the six box-drawing glyphs in the Italic and Bold Italic | holds: from 0.460 to 0.013 and from 0.728 to 0.519 |
| the unshared ink of the currency signs and of Noto Sans's 19 glyphs | holds: the signs from 0.527 to 0.475, 0.454 to 0.373, 0.496 to 0.480 and 0.434 to 0.360; Noto Sans's glyphs from 0.780 to 0.770, 0.697 to 0.693, 0.787 to 0.765 and 0.706 to 0.700 |
| `outline_check.py` | holds: every glyph of the four faces passes, each borrowed glyph as its font's |
| the rebuild from the record | holds: the same bytes |

Three items of the check changed that the prediction did not name:

- `post.italicAngle` is now equal in the four faces. The main branch's build took the Office
  face's italic angle (2ecf88c) after draft 2 was built, so draft 3's italic faces declare Comic
  Sans MS's -10 degrees while their outlines lean by 9. The recipe change of this draft has no
  part in it.
- `GSUB` and `GPOS` differ in 20 of 372,980 shaping samples, all Armenian: the pairs U+0574
  U+0565, U+0574 U+056B, U+0574 U+056D, U+0574 U+0576 and U+057E U+0576 in each face. Comic Sans
  MS's feature `liga` joins each pair into one of the ligatures U+FB13 to U+FB17, and the draft's
  `GSUB`, Comic Relief's own, has no Armenian lookup. While the Armenian was unmapped, the check
  shaped no Armenian sample.

The 94 Armenian glyphs leave 0.516, 0.392, 0.502 and 0.398 of Comic Sans MS's ink unshared. On the
borrowed sheets the Armenian stands in Comic Sans MS's ink boxes, upright in the Regular and
slanted in the Italic. In the Italic the six box-drawing glyphs are upright and their ink lies
within 2 units of Comic Sans MS's. In the Bold Italic they differ by about 43 units at each side,
as Comic Relief Bold's do in the upright Bold. The device data were measured again, as the new
glyphs change the widths that a layout engine gives.

## Draft 4: subscript digits centered on Comic Sans MS's ink

On 2026-11-29 the owner approved moving Comic Relief CF's borrowed subscript digits (U+2080 to
U+2089 from Noto Sans) up to match Comic Sans MS ("you can do all those, allowed. continue to
finish all font work"). Adding `centered` for U+2080 to U+2089 to Noto Sans's `[[borrowed]]`
entry in `recipe.toml` centers each subscript digit's ink on Comic Sans MS's ink in all four
faces without changing its shape.

### Prediction for draft 4

Committed before measuring and building draft 4:

| Check | Prediction | Rejected if |
| --- | --- | --- |
| subscript vertical middles (U+2080 to U+2089) | within 1 unit of Comic Sans MS's ink middle in all four faces (down from 174 to 253 units low) | any subscript digit is more than 1 unit off |
| `compatifont check` against Comic Sans MS 5.15 | same items and counts as draft 3 (`cmap` missing 8, `GSUB` and `GPOS` 20 Armenian samples, `hmtx.advanceWidth` equal in all 2,812 places) | any item changes its result |
| `outline_check.py` | passes all four faces, with 10 centered Noto Sans glyphs per face | any glyph fails |
| `fonts.py check comic-relief-cf` | rebuilds draft 4 equal byte for byte from its record | any byte differs |

### Result of draft 4

All four predictions held:

- Subscript vertical middles (`U+2080` to `U+2089`): 0 units off Comic Sans MS's ink middle on
  every digit in all four faces (`Regular`, `Bold`, `Italic`, `BoldItalic`), down from 174 to 253
  units low.
- Device data: re-measuring with F-Office's xtask at `39097fcc96` changed only the face and source
  headers in the 12 device files; 0 device width rows changed.
- `outline_check.py`: passes all four faces, with 10 centered Noto Sans glyphs per face (`'borrowed
  from Noto Sans, moved up or down passes': 10`).
- Subscript glyph sheet (`H₀₁₂₃₄₅₆₇₈₉`, Regular, Bold, Italic, BoldItalic) was inspected visually
  and every subscript digit sits on Comic Sans MS's vertical position.
- `compatifont check` against Comic Sans MS 5.15 keeps the exact same items and counts as draft 3
  (`cmap` missing 8, `GSUB` and `GPOS` 20 Armenian samples, `hmtx.advanceWidth` equal in all 2,812
  places).

Predicted before the full local checks: all Rust and Python checks, `slophammer-rs`,
`slophammer-py`, `cover.py --check`, `fonts.py size`, `compatifont verify`, and `fonts.py check
comic-relief-cf` pass.

## Gaps

The gaps that draft 4 leaves, against Comic Sans MS 5.15:

- U+058B and U+058C, which no base maps.
- The Armenian ligatures. Comic Sans MS joins five pairs of Armenian letters into U+FB13 to
  U+FB17, and Comic Relief CF draws the two letters; no step of the build copies the Office
  face's ligatures of letters.
- The Bold's box-drawing characters, whose lines are wider than Comic Sans MS Bold's, in the
  upright and the italic faces.
- The slant of the italics: Comic Sans MS's italic faces are true italics, and Comic Relief CF's
  are its upright faces slanted.
