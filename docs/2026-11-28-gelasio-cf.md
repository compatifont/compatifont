# Gelasio CF

The open font in the place of Georgia, built like Caladea CF: each glyph an outline of an open
base, at Georgia's advances, kerning and line values. The watch asked for it on 2026-11-28, from
the font plan that the owner approved that day ("ok sounds good do that").

## Bases

| Part | Base | License | Reserved font names |
| --- | --- | --- | --- |
| Latin, digits, punctuation | Gelasio, SorkinType/Gelasio (commit 7ab20e7e5c) | SIL Open Font License 1.1 | none |
| Cyrillic, Greek and further Latin | Noto Serif (notofonts/latin-greek-cyrillic), at one factor per style | SIL Open Font License 1.1 | none |

Gelasio reserves no name, so the font is named Gelasio CF by the rule of the other fonts.

Gelasio's maker states that it has Georgia's metrics in its Regular, Bold, Italic and Bold Italic.
Against the target's Georgia, the last commit of its repository keeps Georgia's advance in all but
103 of the 1,796 places that both map in the four faces (`examples/gelasio/checks/`): a few Latin
letters such as U+0132 and U+013F, the cedilla, the fractions of the italics, and some Greek. The
build takes Georgia's advance for each of them. Gelasio has TrueType outlines at 2048 units per em,
so the build needs no step 0. Its maker leaves kerning out to match Georgia, yet Georgia kerns 24
pairs in `GPOS`; the build takes Georgia's own pair lookups, as for Calibri and Cambria.

## Characters that Gelasio lacks

The target's Georgia maps 170 or 171 characters more than Gelasio in each face: its Cyrillic, most
of its Greek, a few Latin letters and ligatures, box drawing and some signs. Noto Serif gives those
that it has, at one factor per style, the median over the characters that it gives of Georgia's
ink height over Noto Serif's (`tools/borrowed_scale.py`):

| Style | Characters from Noto Serif | Factor | Quartiles |
| --- | ---: | ---: | --- |
| Regular | 158 | 0.970 | 0.913 to 0.981 |
| Bold | 159 | 0.970 | 0.924 to 0.987 |
| Italic | 158 | 0.966 | 0.916 to 0.984 |
| Bold Italic | 159 | 0.970 | 0.923 to 0.983 |

The soft hyphen and the Greek question mark take Gelasio's glyphs of the characters that Georgia
draws them with. The other characters stay unmapped: 12 in each face, the box drawing, a few
geometric shapes and the eighth note.

## Prediction of the check of the first draft against Georgia

Written before the build, from the check of Gelasio against the same Georgia files
(`examples/gelasio/checks/`) and the checks of Arimo CF, Celeborn CF and Caladea CF. Georgia has one
version in all four faces, so the check runs once.

| Item | Predicted result | Rejected when |
| --- | --- | --- |
| `hmtx.advanceWidth` | equal | any shared character's advance differs |
| the line values of `hhea` and `OS/2`, and the other `OS/2` and `post` values that `open_draft.py` takes | equal | another value differs |
| `post.italicAngle` | differs: the italic faces keep Gelasio's angle of 8.5 degrees, Georgia's is 13 | equal |
| `gasp`, `hdmx`, `LTSH`, `VDMX` | equal | differs |
| `kern`, `MATH`, `vhea`, `vmtx`, `VORG` | absent | either face has one |
| `GPOS.kern` | differs, in under 1 % of the compared pairs | equal, or 1 % or more differ |
| `cmap` | subset, 48 missing characters, 12 in each face | another result or count |
| `glyf` boxes, `GSUB`, `GPOS` | differs | equal |

The level of the whole font is then "widths".

## Result of the first draft

Draft 1 reaches the level "widths" against Georgia 5.59, and every predicted item held but one:

- `hmtx.advanceWidth` is equal in all 2,430 places, and so are the line values and the other
  values that `open_draft.py` takes, and `gasp`, `hdmx` (68,039 places), `LTSH` and `VDMX`.
- `post.italicAngle` differs in the italic faces; `kern`, `MATH`, `vhea`, `vmtx` and `VORG` are
  absent; `cmap` is a subset with the 48 predicted characters missing; the `glyf` boxes, `GSUB` and
  `GPOS` differ.
- **Failed:** `GPOS.kern` is equal in all 52 compared pairs; the prediction expected it to differ in
  under 1 % of them. Georgia kerns few pairs, all between glyphs that the draft has, and the build
  takes its lookups. The prediction came from Calibri and Cambria, which kern far more pairs.

The outline check passes in all four faces: each glyph from Gelasio only moved sideways, each of the
156 or 157 glyphs from Noto Serif at its style's factor.

The glyph sheets show two glyphs that the moves toward Georgia's ink put in a wrong place. In the
Bold Italic, step 2 put the left edge of Gelasio's ß, which has no tail, at the left edge of the
long tail of Georgia's ß: 538 units to the left, further than step 5 can move it back. Its ink
leaves 1.366 of Georgia's ink unshared, against 0.690 at Gelasio's own place. The subscript seven
moved 232 units to the left in the Bold Italic, where the two glyphs barely overlap; it still
covers Georgia's ink better there than at Gelasio's place (1.569 against 1.935). Over all glyphs,
the moves make Georgia's ink better covered: by more than 0.01 of it in 191 to 298 glyphs per face,
and worse by more than 0.01 in 0, 0, 1 and 2 glyphs (Regular, Bold, Italic, Bold Italic).

## Prediction of the second draft

Draft 2 adds `places = "closer"` to the recipe: after the moves, each glyph of Gelasio's advance
whose ink covers Georgia's better at Gelasio's own place goes back there (`base_places.py`). The
device data stay valid, since the step runs after them.

| Item | Predicted result | Rejected when |
| --- | --- | --- |
| The Bold Italic ß | back at Gelasio's place | it stays where draft 1 has it |
| The subscript seven | stays where draft 1 has it | it goes back |
| Glyphs back at Gelasio's place | the 3 that the moves made worse by more than 0.01, and a few that they made worse by less | fewer than 3, or more than 30 in a face |
| Every item of the check against Georgia but the `glyf` boxes | the result and counts of draft 1 | another result or count |
| The outline check | passes in all four faces | a glyph fails |

## Result of the second draft

Every predicted item held:

- The Bold Italic ß is back at Gelasio's place, and the subscript seven stays where draft 1 has it.
- 25, 15, 7 and 15 glyphs went back to Gelasio's place (Regular, Bold, Italic, Bold Italic).
- The check against Georgia has draft 1's result and counts in every item but the left and right
  edges of the `glyf` boxes, which now differ in 2,331 and 2,396 places (2,322 and 2,397 in draft
  1). The level is "widths".
- The outline check passes in all four faces.

The furthest that a glyph of Gelasio's advance reaches outside it beyond Gelasio's own glyph falls
in the Bold Italic from 492 units (the ß) to 166 (the radical sign). The glyph sheets of the four
faces, their borrowed sheets and the cover were looked at.

## The last gaps from Tinos

The watch gave lane C the gaps of the open fonts outside Arabic on 2026-11-28, from the owner:
best effort from OFL bases, with one uniform factor per borrowed font and style. Gelasio CF's
gaps were the 12 characters of each face that neither Gelasio nor Noto Serif maps: six box-drawing
characters, five geometric shapes and the eighth note. `tools/coverage_gap.py` finds all twelve
in Tinos, in each of its four faces. Tinos follows Noto Serif in the recipe, at one factor per
style, the median of Georgia's ink height over Tinos's over the twelve (`tools/borrowed_scale.py`):
1.011 in every style, with quartiles 0.934 to 1.012.

## Prediction of the third draft

Written before the third draft is built:

| Item | Predicted result | Rejected when |
| --- | --- | --- |
| `cmap` against Georgia | equal in each face: nothing missing | any character missing |
| the description's `not_covered` | empty, so it goes | a character left |
| every other item of the check | the second draft's result and counts, but the boxes of `glyf`, which change with the twelve glyphs | another result, or a count off the second draft's outside `glyf` |
| the level | "widths" | another level |
| `outline_check.py` | every glyph passes, Tinos's twelve at 1.011 moved by one x | any glyph fails |
| the borrowed sheets | the box-drawing lines reach the edges of Georgia's cells, so that boxes join; the shapes and the note at Georgia's height | a line short of its cell's edge, or a glyph visibly off Georgia's box |

## Result of the third draft

The third draft was built on 2026-11-28 with the device data measured by F-Office's `xtask` at
907bf33c6c. Two rows of the prediction failed: the counts of the check, and two glyphs of the
sheets.

- **Held:** `cmap` is equal in each face, so every character of Georgia is mapped and the
  description lists nothing as not covered. The level stays "widths".
- **Held:** the outline check passes in all four faces: each glyph from Gelasio only moved
  sideways, each of the 156 or 157 glyphs from Noto Serif at its style's factor, and each of the
  twelve from Tinos at 1.011, moved by one x.
- **Failed, in the counts only:** every item that compares glyph by glyph or character by
  character now compares the twelve new characters of each face too, so its count rose: 2,430 to
  2,478 places for `hmtx.advanceWidth` and `LTSH`, 68,039 to 69,383 for `hdmx`, and 459,958 to
  460,006 shaping samples for `GSUB` and `GPOS`. Each of these items keeps its result: equal, but
  `GSUB` and `GPOS`, which differ as before. The prediction should have said that the counts grow
  with the mapped characters.
- **Held:** the borrowed sheets of the Regular and the Bold Italic show the six box-drawing lines
  across the full cell: the horizontal line runs from −23 to 1,464 units in the cell of 1,451,
  and the vertical line from −628 to 1,885, past Georgia's own −621 and 1,864, so that boxes
  join. The black circle, the white bullet and the two small squares stand within 60 units of
  Georgia's ink box.
- **Failed:** two glyphs stand visibly off Georgia's box. Tinos's white square (U+25A1) is 1,239
  units wide against Georgia's 944, so that it runs 148 units past its advance into the next
  cell, and Tinos's eighth note (U+266A) is 638 units wide against 950. Tinos draws the square
  larger and the note smaller than Georgia does, in proportion to its box drawing. No open font
  of `bases/` draws both near Georgia's size at one factor: over Georgia's ink height, the
  square's ratio and the note's differ by 0.21 to 0.48 in each (Tinos and Arimo 0.771 and 1.246,
  Intos 0.701 and 0.958, STIX Two Math 0.549 and 0.807). A font borrowed for one glyph at its own
  factor would scale glyph by glyph under another name, so both stay from Tinos.
