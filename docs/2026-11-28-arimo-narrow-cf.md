# Arimo Narrow CF, the open font for Arial Narrow

Arimo Narrow CF is the open font in the place of Arial Narrow: Arimo's outlines squeezed across by
one factor for the whole font, at Arial Narrow's advances, kerning, line values and device data.

## Approval

The watch relayed the order on 2026-11-28, with the owner's words. Asked "May lane G build Arimo
Narrow CF this way, with the 82% squeeze as a recorded exception?", Onur answered "yes it can". The
order asks for Arimo CF's outlines squeezed by one horizontal factor for the whole font, with
Arial Narrow's widths, kerning and line values, a list of the gaps, and the squeeze recorded in
`AGENTS.md` beside the outline rule as an exception.

## Arial Narrow

Arial Narrow 2.40 has four faces in the target's font folder (`windows-ARIALN.TTF`,
`windows-ARIALNB.TTF`, `windows-ARIALNI.TTF`, `windows-ARIALNBI.TTF`). As measured on
2026-11-28:

- Each face maps 656 characters with 663 or 664 glyphs, 2048 units per em, and has a `kern`
  table (210 pairs in Regular and Italic, 194 in Bold and Bold Italic), the device tables
  `hdmx`, `LTSH` and `VDMX`, and no `GSUB`, `GPOS` or `GDEF`.
- It is Arial squeezed across: over the characters that both map, the median ratio of each
  advance to Arial 7.06's is 0.820 in every face (quartiles 0.8198 to 0.8207), the median ratio
  of the ink widths 0.820 (quartiles 0.8196 to 0.8213), and of the ink heights 1.000.
- Its line values: `hhea` 1916, -434 and 0 in every face; Windows ascent 1888, 1910, 1873 and
  1916, descent 431, 431, 431 and 434 (Regular, Bold, Italic, Bold Italic).
- Arimo's four faces map all 656 characters, so no glyph is borrowed and no character stays
  unmapped.

## Plan

The build (`fonts/arimo-narrow-cf/recipe.toml`) takes Arimo CF's steps without the Arabic, the
added characters and the moves, as Arial Narrow has none of those characters:

0. Step 0 (`tools/build/base_faces.py --squeeze 0.82`) writes Arimo's four faces with every
   x coordinate of each outline, each component's x offset and each advance times 0.82, rounded
   to a unit; nothing else of a glyph changes, and nothing moves up or down. The later steps and
   the outline check read these faces as the base, as they read Caladea's faces after the curve
   conversion.
1. The steps of Arimo CF on the squeezed faces, with Arial Narrow as the Office font: its
   advances, `kern` table pairs, line values and character coverage, its device data measured
   with F-Office's layout engine, and each glyph moved sideways toward Arial Narrow's ink.

The factor is 0.82, the ratio of Arial Narrow's advances and ink widths to Arial's. Arimo has
Arial's advances, so its outlines at 0.82 stand as wide as Arial Narrow's.

## Prediction for draft 1

Written before the step is coded and the draft is built:

- P1. The compatifont check against Arial Narrow 2.40 gives the level `widths` in each face, with
  `cmap` equal (656 characters), the `kern` table, `gasp`, `hdmx`, `LTSH`, `VDMX` and every
  `hhea`, `OS/2` and `post` value equal. `GSUB` and `GPOS` differ, as the draft keeps Arimo's
  `GSUB` and gets a `GPOS` kern feature of the `kern` pairs, as Arimo CF does, while Arial
  Narrow has neither.
- P2. `outline_check.py` passes every glyph of the four faces against the squeezed Arimo faces:
  each glyph with contours is the base's, moved by one x.
- P3. `fonts.py check` rebuilds the draft byte for byte.
- P4. On the cover, the letters stand as narrow as Arial Narrow's, with Arimo's heights.

## Changes after the prediction

The first two builds stopped, and each fault changed the plan before any result was counted:

- Arial Narrow's `OS/2` table is of version 1, without `sxHeight`, `sCapHeight` and the fields
  after them, and `open_draft.py` failed to copy them. A draft now takes its Office face's `OS/2`
  version when that version is older than 2, so that it lacks the same fields. No other font's
  Office face has such a version.
- Arial Narrow has no `GSUB`, `GPOS` or `GDEF`, and `office_values.py` corrects kerning and mark
  places against the Office face's `GPOS`. A draft now drops each of the three tables that its
  Office face lacks, and lays out by its `kern` table alone, as Arial Narrow does; for such a
  font, the new step `plain_values.py` gives the Office face's `gasp`, `VDMX` and `LTSH` values
  in the place of `office_values.py`. No other font's Office face lacks one of the three.

So the part of P1 about `GSUB` and `GPOS` no longer holds as written: the draft has neither,
as Arial Narrow has neither. The device data were measured again on the new draft.

## Draft 1

Draft 1 was built on 2026-11-28 with the device data measured by F-Office's layout engine at
revision 7d25911d07. The results against the prediction:

- P1 fails in three values; the rest holds. The level of the check against Arial Narrow 2.40 is
  `layout`, above `widths`: `cmap` (656 characters), the advances, the `kern` table, `gasp`,
  `hdmx`, `LTSH` and `VDMX` are equal in all four faces, and so are `GSUB` and `GPOS`, which
  neither font has. Every `hhea`, `OS/2` and `post` value is equal but three:
  `OS/2.usWidthClass` (Arimo's 5, normal, against Arial Narrow's 3, condensed), which
  `open_draft.py` does not copy; `post.italicAngle` of the italics (Arimo's -12 against Arial
  Narrow's -9.7), which neither the squeeze nor `open_draft.py` changes; and
  `OS/2.ulCodePageRange`, whose second half has one more bit set than Arial Narrow's, as in
  Arimo CF.
- P2 holds. `outline_check.py` passes every glyph of the four faces against Arimo's faces after
  step 0: 3,280 from the base in Regular and Bold, 3,285 in the italics, and 21 empty glyphs.
- P3 and P4 were not checked on draft 1, as draft 2 follows at once.

## Prediction for draft 2

Draft 2 copies Arial Narrow's `OS/2.usWidthClass` (`open_draft.py`, a value that no other font's
check finds different, so no other font changes), and step 0 squeezes the slant with the outlines:
an italic face's `post.italicAngle` becomes the angle of its slant after the squeeze, atan(0.82 x
tan 12 degrees) = 9.89 degrees, and the run of its caret slope 0.82 times its own. Written before
these changes are coded:

- P5. The check against Arial Narrow 2.40 gives the level `layout` with every value equal as in
  draft 1, and also `OS/2.usWidthClass`. `post.italicAngle` still differs in the italics (-9.89
  against -9.7), and `OS/2.ulCodePageRange` still differs.
- P6. `outline_check.py` passes every glyph of the four faces, with the same counts as draft 1.
- P7. `fonts.py check` rebuilds draft 2 byte for byte.
- P8. On the cover, the letters stand as narrow as Arial Narrow's, with Arimo's heights.

Added before the glyph sheets were drawn:

- P9. On the glyph sheets of Regular and Bold Italic against Arimo's faces after step 0, each
  glyph that differs has its base's shape, only moved sideways or given another advance, and the
  largest move of a left edge is under 50 units, as Arimo's ink is Arial's and so stands near
  Arial Narrow's after the squeeze.

## Draft 2

Draft 2 was built on 2026-11-28 with device data measured again on it.

- P5 holds. The check gives the level `layout` with 35 values equal, `OS/2.usWidthClass` among
  them; `post.italicAngle` differs in the italics (-9.887 against -9.7) and `OS/2.ulCodePageRange`
  differs.
- P6 holds, with the counts of draft 1.
- P7 holds: `fonts.py check` rebuilds the six files byte for byte.
- P8 holds. The cover's letters stand as narrow as Arial Narrow's: a test line of letters, digits
  and kerned pairs at 48 pixels is 735 pixels wide in Regular in both fonts and 765 in Bold Italic
  in both, against 896 in Arimo.
- P9 fails. Each glyph has its base's shape, but the largest move is 572 units, not under 50.
  The glyphs that move most are box-drawing and block characters, shapes, arrows and math signs,
  each at an advance of about Arimo's own in a squeezed outline: Arial Narrow does not squeeze
  every glyph.

Arial Narrow keeps Arial's outline and advance for some characters. Over the characters that both
map, the ink width and the advance of these are within 5% of Arial's in all four faces, while
every other glyph is squeezed: 99 characters, the same in the four faces (the degree, plus-minus,
micro and division signs; U+2126, U+212E; the arrows U+2190 to U+2195 and U+21A8; the math signs
U+2202 to U+2265 that Arial maps; U+2302, U+2320, U+2321; the box-drawing and block characters;
the shapes of U+25A0 to U+25D9; and U+263A to U+266B). Six more are so in some faces only: U+03BC,
U+203E, U+2113, U+25AA, U+25AB and U+25E6. A squeezed glyph in a full cell leaves box-drawing
lines that do not join.

## Plan and prediction for draft 3

Step 0 keeps Arimo's outline and advance for the 99 characters of all four faces, listed in the
recipe as `unsqueezed`, and squeezes every other glyph by 0.82. A kept glyph is Arimo's, unchanged,
as the outline rule asks; the one factor stays the same for every glyph that is squeezed. Where a
squeezed composite uses a kept glyph as a component (U+2103 and U+2109 use the degree sign), step 0
writes out the composite's outline in full and squeezes that, so that the kept glyph stays whole.
The six characters of some faces only stay squeezed, and go on the list of gaps. Written before
the change is coded:

- P10. The check against Arial Narrow 2.40 gives the level `layout` with the 35 values of draft 2
  equal; `post.italicAngle` and `OS/2.ulCodePageRange` still differ.
- P11. `outline_check.py` passes every glyph of the four faces against the faces of step 0, with
  the counts of draft 2.
- P12. On the glyph sheets of Regular and Bold Italic against the faces of step 0, no glyph of the
  99 characters moves by more than 50 units, and the largest move of any glyph is under 300 units.
- P13. In a line of box-drawing characters at 48 pixels, the lines join in the draft as in Arial
  Narrow.
- P14. `fonts.py check` rebuilds draft 3 byte for byte.

## Draft 3

Draft 3 was built on 2026-11-28 with device data measured again on it. Draft 2's faces were not
committed; its device data and these results are.

- P10 holds. The check gives the level `layout` with the 35 values of draft 2 equal;
  `post.italicAngle` and `OS/2.ulCodePageRange` differ.
- P11 holds, with the counts of draft 2: step 0 now keeps the 99 glyphs and writes out U+2103 and
  U+2109, and each glyph of the draft is the glyph of step 0, moved sideways.
- P12 fails. The 99 kept glyphs have Arimo's advances, as Arial Narrow has Arial's, but many move
  far: the largest move is 725 units, the right half block's. Arial Narrow keeps Arial's outline
  for these characters but not Arial's place: in many of them, the box-drawing corners, the
  blocks, the shapes and the circles, its ink starts at the origin (the right half block's ink is
  at 0 to 748, against Arial's 726 to 1474). The build moves each glyph sideways to Arial Narrow's
  ink, as it does for every glyph, so these moves are right; the prediction did not know of the
  places. Outside the 99, the largest moves are those of glyphs whose Arimo advance differs from
  Arial's, such as the florin (232 units).
- P13 holds. In lines of box-drawing characters, blocks, shades and signs at 48 pixels, the lines
  join and break at the same places in the draft as in Arial Narrow, in Regular and Bold.
- P14 holds: `fonts.py check` rebuilds the six files byte for byte.

## Draft 3 on the current main

Main moved while draft 3 was built: Comic Relief CF came in, with changes to step 0 and
`open_draft.py` that run only for its own recipe. The record pins the trees of `tools/build` and
`bases`, so draft 3 is built again on the rebased branch. Written before that build:

- P15. The four faces are byte for byte those of draft 3 before the rebase, so the device data
  stay; only `BUILD.toml`'s trees change.

P15 holds: the four faces have the SHA-256 values of draft 3 before the rebase, and only
`BUILD.toml` changed.

## Plan and prediction for draft 4

The watch gave lane C the gaps of this font on 2026-11-28, from the owner's "lets finish font
work first": the italic angle, the code page bits, the six characters that Arial Narrow keeps at
Arial's width in some faces only, and the shorter arrows. Draft 4 takes all four.

The code pages need no change of this font: main's step 1 now takes the Office face's second code
page range too.

The italic angle is a value of `post` that a layout can read, and step 1 takes it from the Office
face, as it takes the underline's place and thickness. The angle of the squeezed outlines stays
as it is: the italics' glyphs keep Arimo's slant squeezed by 0.82. The change reaches every font
at its next draft, and seven checks show the angle differing today.

The six characters show that the list of draft 3 rests on the wrong question. Arial Narrow keeps
Arial's glyph where its ink width is Arial's, but the draft's glyph is Arimo's, and Arimo draws some
of these characters otherwise than Arial. Its arrows, for one, stand at about 0.64 of Arial's size.
The new `tools/build/unsqueezed_fit.py` asks the question directly. For each character and face, it
measures the ink that Arimo's glyph and Arial Narrow's glyph do not share, as a share of Arial
Narrow's ink, at the glyph's best sideways place, once at Arimo's own width and once squeezed by
0.82. Run on the faces of step 0 without and with the squeeze, it finds 100, 100, 95 and 99
characters in the Regular, Bold, Italic and Bold Italic that fit better at their own width. Of draft
3's 99, 81 to 83 fit better at their own width in each face, and 14 to 19 other characters do too.
Among them are ℓ in all four faces, μ in the Italic and the white bullet U+25E6 in all four. The
small squares U+25AA and U+25AB fit better squeezed, as Arimo draws them larger than Arial does, and
so does U+203E. The recipe's `unsqueezed` becomes one list for each style: each face keeps at its
own width the characters that fit better so, but for the five whose glyph is a composite (U+00BE,
U+017C, U+0390, U+203C, U+215E), as its components serve other glyphs, and the arrows below. That
gives 92, 93, 89 and 91 characters, of which 76, 78, 76 and 78 are of draft 3's list.

The arrows U+2190 to U+2195 and U+21A8 come from Noto Sans Math, which draws them in about
Arial's proportions, through the `replaces` of a borrowed font. Arial Narrow has the same arrows
in all four faces, at Arial's width. `tools/borrowed_scale.py` with `--shared --range
2190-2195,21A8-21A8` gives Noto Sans Math's factor over the seven arrows as 0.901 (quartiles 0.900
to 0.949). At that factor its leftwards arrow is 1,679 units long and 720 high, against Arial
Narrow's 1,889 and 719 and Arimo's 1,212 and 480. The white square U+25A1 stays a gap: Noto Sans
Math draws it larger still than Arimo.

The faces of every step change, so the device data are measured again. Written before the change
is coded:

- P16. The check against Arial Narrow 2.40 gives the level `layout`, with `post.italicAngle` and
  `OS/2.ulCodePageRange` now equal in all four faces and every value of draft 3 that is equal
  still equal. Rejected when either of the two differs or another value stops being equal.
- P17. `ink_overlap.py measure` of each face with draft 3 as before and draft 4 as after gives a
  lower mean of unshared ink after than before in each face and script that the change touches,
  and makes more glyphs better than worse in each face. Rejected when a face's mean rises.
- P18. On a sheet of the arrows, each arrow of draft 4 stands within 12% of Arial Narrow's length
  and height. Rejected when one is shorter or longer than that.
- P19. `outline_check.py` passes every glyph of the four faces, and `fonts.py check` rebuilds
  draft 4 byte for byte.

## Draft 4

Draft 4 was built on 2026-11-28 with device data measured again on it. Its faces were not
committed, as a sheet showed a fault of the fit tool that draft 5 fixes; its device data and these
results are.

- P16 holds. The check gives the level `layout`, with `post.italicAngle` and
  `OS/2.ulCodePageRange` now equal in all four faces; the other values keep their results, and only
  the four glyph boxes differ.
- P17 holds. The mean unshared ink falls in each face, from 0.313 to 0.304 in the Regular, 0.254
  to 0.246 in the Bold, 0.323 to 0.314 in the Italic and 0.264 to 0.256 in the Bold Italic, and
  rises in no script; 27 to 34 glyphs of each face are better and 2 worse. The two worse glyphs
  are the same in each face: U+21A8 and the right half block U+2590.
- P18 holds. Each of the seven arrows stands within 11.1% of Arial Narrow's length and height in
  each face: the leftwards and rightwards arrows are 11.1% shorter, the upwards and downwards
  arrows 5% lower, U+21A8 8.9% lower, and the others within 0.7%. On a sheet at 96 pixels per em
  the arrows have Arial Narrow's size in the Regular and the Italic, with strokes a little heavier.
  Noto Sans Math draws the base of U+21A8 just below the arrowhead, where Arial Narrow leaves a
  gap; this is why its ink is worse, though its size is much nearer.
- P19 was not tested, as the faces were replaced.

The sheet showed the right half block squeezed, and narrower than Arial Narrow's, though draft 3
kept it at Arimo's width and covered Arial Narrow's ink to 0.029. The fit tool searched the best
place within 0.3 em of the glyph's own place, but the build first centers each glyph's ink box on
the Office glyph's and then searches within 0.1 em. Arial Narrow draws the right half block's ink
from the origin, about 0.35 em left of Arimo's, so the tool never saw the glyph where the build
puts it.

## Plan and prediction for draft 5

The fit tool now places each glyph as the build does: its ink box centered on the Office glyph's,
then its best place within 0.1 em. Run again on the same faces, it adds U+2590 in each face and
drops nothing, so the lists grow to 93, 94, 90 and 92 characters. Nothing else changes; the device
data are measured again, as step 0 changes. Written before the build:

- P20. The check gives the same results as draft 4's.
- P21. `ink_overlap.py measure` with draft 4 as before and draft 5 as after gives U+2590 better in
  each face, with about draft 3's share, and no other glyph better or worse by more than 0.001.
  Rejected when another glyph moves more than that.
- P22. `outline_check.py` passes every glyph of the four faces, and `fonts.py check` rebuilds
  draft 5 byte for byte.

## Draft 5

Draft 5 was built on 2026-11-28 with device data measured again on it.

- P20 holds. The check gives the results of draft 4: the level `layout`, every value equal but
  the four glyph boxes.
- P21 holds. Only U+2590 changes: its unshared ink falls from 0.205 to 0.029 in each face, as in
  draft 3, and no other glyph is better or worse. Against draft 3, the mean unshared ink of the
  faces falls from 0.313 to 0.304 in the Regular, 0.254 to 0.246 in the Bold, 0.323 to 0.314 in
  the Italic and 0.264 to 0.255 in the Bold Italic.
- P22 holds. `outline_check.py` passes every glyph of the four faces against the faces of step 0
  and Noto Sans Math's arrows at 0.901, and `fonts.py check` rebuilds the ten files byte for byte.

The sheets looked at: `mark_sheet.py` of the arrows, U+2590, ℓ, ◦, μ, the small squares, the
overline and ≤ in Arial Narrow, draft 4 and draft 3, in the Regular and the Italic; and
`glyph_sheet.py` of draft 5 against draft 3 in each face, which draws the glyphs that the draft
changes: the arrows at their new size, the kept glyphs at Arimo's width, the math signs that are
now squeezed, and the composites written out from their changed parts.

The plan of draft 4 counted seven checks whose italic angle differs from the Office face's; there
are six, those of Arimo Narrow CF, Caladea CF, Celeborn CF, Comic Relief CF, Gelasio CF and Tinos
CF.

## Gaps

What draft 5 does not match in Arial Narrow 2.40:

- Arimo's own drawings where they differ from Arial's. Arial Narrow keeps Arial's glyph at
  Arial's width for some characters whose Arimo glyph does not cover it better unsqueezed, such as
  ≤ and ≥ in the Regular and the Italic, the shades U+2591 and U+2592 and the small squares U+25AA
  and U+25AB, which Arimo draws larger; the overline U+203E, which Arimo draws shorter and lower;
  and the white square U+25A1, which Arimo draws larger and Noto Sans Math larger still. A glyph
  keeps its place and advance, so this changes no layout.
- The arrows of Noto Sans Math: the leftwards and rightwards arrows are 11% shorter than Arial
  Narrow's, the strokes a little heavier, and the base of U+21A8 sits just below the arrowhead,
  where Arial Narrow leaves a gap.
- Five composites whose parts serve other glyphs stay squeezed in the faces where their glyph would
  fit better at Arimo's width: U+00BE, U+017C, U+0390, U+203C and U+215E.
- Glyph boxes (`glyf.xMin` and the other three) differ, as each outline is Arimo's.
