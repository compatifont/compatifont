# Caladea Math CF, the open font for Cambria Math

Caladea Math CF is the open font in the place of Cambria Math: Caladea CF's Regular at Cambria
Math's advances and line values, with the math characters that Caladea and Noto Serif lack from
STIX Two Math, and Cambria Math's `MATH` table as dimensions.

## Approval

The watch relayed the order on 2026-11-28, with the owner's words. Asked whether missing glyphs
could come from a LaTeX math font, Onur answered "ok sounds good do that. ink can differ yes. we
just want equations to be typeset good enough". The order names STIX Two Math (OFL), and not TeX
Gyre or Latin Modern, whose GUST license would mix licenses; it asks for the target's widths,
kerning and line values, a list of the gaps, and Cambria Math's `MATH` numbers (its constants and
the size of each variant) as dimensions, with no closed outline.

## Cambria Math

Cambria Math is the second face of the collection with Cambria's Regular (`windows-cambria.ttc`,
version 6.99). As measured on 2026-11-28:

- It has the same 7,614 glyphs as Cambria's Regular and maps 4,650 characters, one more than
  Cambria's Regular. Caladea CF's Regular maps 2,229 of them; it lacks the math alphanumerics,
  most arrows and operators, and the Armenian and Coptic letters.
- 18 advances and 15 Latin outlines differ from Cambria's Regular, and its line values are far
  taller: `hhea` 1595, -455 and 353 (Cambria's Regular 1946, -455, 0), Windows 6383 and 5045
  (1946 and 455).
- Its `MATH` table has 56 constants, 312 italic corrections, 439 top accent places, math kerns
  for 438 glyphs, 227 extended shapes, and constructions for 56 glyphs that grow taller (265
  variants, 22 assemblies) and 37 that grow wider (109 variants, 28 assemblies). Most variants
  and parts are glyphs without a character.
- Its `GSUB` has the math features `ssty` (script forms: 252 glyphs with 2 forms each, 7 of the
  504 at the base glyph's advance), `flac` (flattened accents, 32) and `dtls` (dotless forms, 34).

F-Office reads the constants, italic corrections, top accent places, math kerns, vertical
variants and horizontal constructions, and the `ssty`, `flac` and `dtls` features.

## STIX Two Math

STIX Two Math 2.13 (stipub/stixfonts, the release tag v2.13, commit 37308d4458) is under the SIL
Open Font License 1.1, with no reserved font name in that release's license (a later license on
the project's main branch reserves "TM Math", which Caladea Math CF does not use either). Its
TrueType face is in `bases/stix-two-math-2.13`, checked against the release's Git objects.

- It draws 2,289 of the 2,421 characters that Caladea CF's Regular lacks. The other 132 are the
  Coptic letters U+03E2 to U+03EF, the Armenian letters and signs, the Armenian ligatures U+FB13 to
  U+FB17, the baht sign U+0E3F, nine arrows (U+21EB to U+21F3), U+2581, U+27CA, U+27CE, U+27CF,
  five arrows of U+2B00, the brackets U+3014 to U+3017 and U+FE00.
- It has a construction for 51 of Cambria Math's 56 taller glyphs (not U+2044, U+2045, U+2046,
  U+29FC, U+29FD), and for 27 of its 37 wider ones (not U+0306, U+0333, U+033F, U+20E9, U+2906,
  U+2907, nor the four without a character).
- Its one factor against Cambria Math is 1.001 by ink height over the 2,286 characters that it
  gives (quartiles 0.899 to 1.020; 0.994 by ink width), and Noto Serif's stays 0.929, as for
  Caladea CF (`tools/borrowed_scale.py`).

## Plan

The build (`fonts/caladea-math-cf/recipe.toml`) takes Caladea CF's steps on Caladea's Regular,
with Cambria Math as the Office face, and a last step before the names, `math_table.py`:

1. Caladea's Regular at Cambria Math's advances, kerning and line values, Noto Serif's glyphs at
   0.929 and then STIX Two Math's at 1.001 for the characters that Caladea lacks; a character
   that no base draws stays unmapped.
2. The `MATH` table: Cambria Math's constants, and the italic correction, top accent place, math
   kerns and extended shape of each glyph of a character that the draft maps, without device
   tables.
3. For each of Cambria Math's constructions whose character STIX Two Math also makes taller or
   wider, Cambria Math's variant sizes and assembly numbers (connector lengths, advances, flags,
   the overlap) with glyphs of the draft: a variant that the draft lacks is STIX Two Math's
   variant whose size at 1.001 is nearest, and a part is STIX Two Math's part in the same place.
   Each new glyph has Cambria Math's advance for that variant or part and moves sideways only,
   its ink centered on Cambria Math's; it keeps STIX Two Math's height and place above the
   baseline, as the outline rule allows no move up or down.
4. A new `GSUB` with the `ssty`, `flac` and `dtls` forms in Cambria Math's scripts. A form that
   the draft lacks is the source glyph of the draft, as one component moved sideways by Cambria
   Math's change of left side, at Cambria Math's advance for the form; a dotless form without a
   character of its own is left out.

The glyphs of steps 3 and 4 come after the device steps, as the added glyphs of other fonts do.
`tools/build/outline_check.py` checks the STIX Two Math glyphs as borrowed ones and the forms as
the draft's own glyphs moved sideways.

## Prediction for draft 1

Written before the draft is built and checked:

- P1. The compatifont check against Cambria Math 6.99 gives the level `widths`, with the `kern`
  table and every `hhea`, `OS/2`, `post` and `gasp` value equal; `cmap` lacks between 125 and 140
  characters, the 132 above less any that Noto Serif draws.
- P2. The draft's `MATH` constants all equal Cambria Math's. Its constructions number 51 taller
  and 27 wider, each variant and part with Cambria Math's numbers; italic corrections, top accent
  places and math kerns are Cambria Math's for every glyph that the draft maps and Cambria Math
  lists.
- P3. Every `ssty` source of a character that the draft maps has both its forms, at Cambria Math's
  advances; at least 30 of the 32 `flac` sources and 28 of the 34 `dtls` sources have theirs.
- P4. `outline_check.py` passes every glyph.
- P5. `fonts.py check` rebuilds the draft byte for byte.

Added before the glyph sheets were drawn:

- P6. On the sheet of STIX Two Math's characters, each glyph stands about as tall as Cambria
  Math's ink box beside it. On the sheet of the growing signs, each sign's variants grow from left
  to right, and each part of an assembly is the piece in its place (an end, a middle or an
  extender).

## Draft 1

Draft 1 (`fonts/caladea-math-cf/BUILD.toml`, version 6.99.1) was built on 2026-11-28 with Cambria
Math's device data measured by F-Office's layout engine; the face has no device rows to apply
(`device/Regular.deltas.tsv`).

Two faults were found and fixed while the draft was built, after the prediction was written and
before the results below were counted:

- Caladea's `cmap` has no subtable for characters beyond U+FFFF, so the first build dropped the
  1,131 characters there, the math letters and digits that STIX Two Math gives. `open_draft.py` now
  adds a format 12 subtable when the Office face maps a character beyond U+FFFF and the base has
  none.
- 23 of Cambria Math's dotless math letters (`dtls`) are glyphs without a character, which the
  first build left out. `math_table.py` now takes STIX Two Math's dotless form of the same letter.

After Gelasio CF and Sindar CF joined the main branch, the draft was built again on it, so that
its record names the main branch's build steps and bases. Predicted before that build: the face
and its lists are equal byte for byte to the draft before, and only the record's inputs change,
as the new steps (`places = "closer"` and Gelasio's and Selawik's bases) do not reach this recipe.
This held: the face and the four lists are the same, and the record's inputs name the new trees.

The results against the prediction:

- P1 holds. The level is `widths`; the `kern` table, `gasp` and every `hhea`, `OS/2` and `post`
  value are equal. `cmap` lacks 135 characters: the 132 above, and U+2061 to U+2063, which Cambria
  Math draws as visible signs and STIX Two Math without ink. `GPOS.kern` differs in 2,658 of
  637,246 pairs (at most 280 units, Latin and Greek): the kerning correction of `office_values.py`
  shapes each pair with Cambria Math's `GSUB`, which breaks some accented letters into a letter and
  a mark, and corrects the pair to that result, while the check compares the kerning lookups
  alone. Caladea CF differs in the same way in 230 pairs. `GSUB` and `GPOS` differ in 59,506 and
  72,184 of 405,384 samples; the draft's `GSUB` holds only the three math features, and these
  samples were not looked at one by one.
- P2 holds. The 56 constants are Cambria Math's. The draft has 51 taller constructions (236 of
  Cambria Math's 265 variants, 20 of its 22 assemblies) and 27 wider ones (73 of 109 variants, 21
  of 28 assemblies), each with Cambria Math's numbers. All 312 italic corrections and 438 math
  kerns are kept, and 424 of 439 top accent places and 199 of 227 extended shapes: the others
  belong to glyphs that the draft does not have. The check's `MATH` item differs in 13 of 1,256
  places: the constructions and assemblies that STIX Two Math lacks.
- P3 holds for `ssty` and fails for `flac` and `dtls`. All 248 `ssty` sources of mapped characters
  have both forms (4 more sources have no character). `flac` has 23 of 32 sources and `dtls` 26 of
  34, below the 30 and 28 predicted: every source with a character has its form except U+2071,
  whose dotless form STIX Two Math lacks. The missing sources are Cambria Math glyphs without a
  character: four wider breves, and 5 `flac` and 7 `dtls` glyphs outside any construction.
- P4 holds. `outline_check.py` passes all 5,450 glyphs: 415 from Caladea, 1,794 from Noto Serif,
  2,567 from STIX Two Math, 519 copies and 155 empty glyphs.
- P5 holds. A second build from the record is equal byte for byte.
- P6 holds. On a sheet of every tenth STIX Two Math glyph, each stands about as tall as Cambria
  Math's ink box. On the sheets of the constructions, the parentheses, brackets, braces, integrals,
  radicals and large operators grow from left to right, the accents and arrows grow wider, and
  each part of an assembly is the end, middle or extender of its place.

## The sizes of the signs and variants

### Approval

On 2026-11-28 Onur saw on F-Office's font comparison page (Caladea Math CF, the equation samples)
that "the sum signs have different sizes and things shift around", and answered "yes" to the
watch's order to fix it in the font by the borrowed-font rule: one uniform factor for STIX Two
Math, measured on Cambria Math's own math glyphs and not on letters.

### What was wrong

The watch measured draft 1 against Cambria Math by ink (here as ratios of draft 1 over Cambria
Math, width and height):

- The math signs whose Cambria Math outline is not Cambria's text sign (the 15 signs + < = > ¬ ±
  × ÷ − ∕ ∫ ≈ ≠ ≤ ≥) kept Caladea's text outlines inside Cambria Math's wider advances: + 0.68 and
  0.65, − 0.66 and 0.82, = 0.69 and 0.73, ± 0.68 and 0.70. A small sign in a wide box reads as
  shifted spacing.
- The variants took STIX Two Math's glyphs in Cambria Math's places by order, not by size. ∑'s
  base is 0.70 and 0.73, and its four variants stand 0.73, 0.91, 0.69 and 0.46 of their slots
  (Cambria Math's variants are as tall as their slots); ∫'s 0.93, 0.71, 1.09 and 0.73; ('s 0.92,
  0.98, 1.01 and 0.97.

The places on the line are the same (the advances are equal); the ink sizes differ.

### Measured for the fix

- STIX Two Math's factor of draft 1, 1.001, was measured mostly on math letters. Measured on
  Cambria Math's math signs instead, the 15 signs above and the other math symbols (category Sm)
  of the `MATH` table's coverage that STIX Two Math draws, 65 in all, it is 0.950 by ink height
  (quartiles 0.834 and 1.060; 0.901 by ink width). The command is in the recipe.
- The math letters' own median is 1.014, so at 0.950 the math letters from STIX Two Math stand
  about 6% smaller than Cambria Math's, where at 1.001 they stood at its size. One factor cannot
  give both; the order puts the signs first.
- Of the 65 signs, Caladea draws 26 and Noto Serif one (⅀); STIX Two Math draws all 65.
- STIX Two Math's large operators (∑ ∏ ∐ ⋀ ⋁ ⋂ ⋃ ⨀ to ⨉ and ⅀) have a base glyph and one display
  glyph each and no assembly, so they cannot fill Cambria Math's larger slots. The integral ∫, the
  radical, the vertical bars and the parentheses, brackets, braces, floors and ceilings have STIX
  assemblies.

### Plan

1. STIX Two Math at 0.950. It also draws the 27 signs that Caladea and Noto Serif draw
   (`replaces` in the recipe, `borrowed_glyphs.py --replace`), each centered across on Cambria
   Math's ink, at Cambria Math's advance.
2. Each variant slot of a Cambria Math construction that the draft lacks takes the STIX Two Math
   variant whose ink along the axis is within 15% of the slot's size, each variant at most once in
   a construction, in the order of sizes, as many slots as can be and then the nearest
   (`math_table.py`). STIX Two Math's base glyph is not one of them, as the draft's base is
   already in slot 0. A slot without one is STIX Two Math's parts assembled to the slot's size,
   end to end with even overlaps, as a glyph of components, centered on Cambria Math's ink across
   and along the axis (`FACE.assembled.tsv`). Without parts, the slot takes the nearest STIX
   variant again and is listed as a gap.
3. A new check, `tools/build/math_ink.py`, compares each math sign (the 65) and each variant slot
   with Cambria Math's by ink: a sign's width and height within the limit L of Cambria Math's, a
   slot's length along its axis within A, and across it within L. A sign or slot that misses a
   limit fails when STIX Two Math at 0.950 has a glyph or parts that meet the limits, so that the
   build should have chosen it; else it is a gap, which the one factor cannot close, printed with
   its ratios. The limits are L = 0.25 and A = 0.15 (committed here, before the build).
4. `outline_check.py --assembled` checks each assembled slot as its listed STIX parts at their
   listed offsets, and the parts and replaced signs as borrowed glyphs.
5. Draft 2, measured again, as the device data name the face that they were measured on.

### Prediction for the check of draft 1

Written before the check runs on draft 1, with the arguments of draft 2 (L = 0.25, A = 0.15, STIX
Two Math at 0.950, the 65 signs):

- B1. It fails. The signs + − = ± and ∑ fail: Caladea's text signs, which STIX Two Math at 0.950
  would meet. More of the 27 that Caladea draws fail.
- B2. ∑'s two largest slots, and the largest slots of the other large operators, are gaps. ∫'s
  slots of 0.71 and 0.73 fail if STIX Two Math's integral parts are within 0.25 across (I do not
  know their width). The parentheses' slots pass.

### Prediction for draft 2

Written before draft 2 is measured and built:

- P7. `math_ink.py` exits 0. The signs: 45 pass, none fails, and 20 are gaps (| ⁄ ∏ ∐ ∫ ≠ ⋀ ⋁ ⋂ ⋃
  ⏞ ⏟ ⨀ ⨁ ⨂ ⨃ ⨄ ⨅ ⨆ ⨉, whose STIX glyph at 0.950 is more than 0.25 off), give or take one from
  rounding. + is about 0.94 and 0.91 of Cambria Math's width and height, − 0.94 and 0.99, = 0.91
  and 0.97, ± 0.94 and 0.76, ∑ 1.20 and 1.08.
- P8. The slots: none fails, and each slot that is no gap is within 0.15 along its axis. The gaps
  are the large operators' slots beyond STIX Two Math's display glyph, slots whose STIX glyphs or
  parts are more than 0.25 off across (as the signs of P7), and accents and other wider glyphs
  that STIX Two Math does not grow so far. ∑'s slots 0 and 1 pass and 2 and 3 are gaps; ∫'s four
  slots are within 0.15 along; the parentheses' four slots pass.
- P9. `outline_check.py` passes every glyph, with the replaced signs and the parts as borrowed
  glyphs and the assembled slots as their parts.
- P10. The measure finds no device rows, as for draft 1. The compatifont check against Cambria Math
  6.99 gives the level `widths` with the same items as draft 1; `MATH` differs in the same 13
  places.
- P11. `fonts.py check` rebuilds draft 2 byte for byte.
- P12. On the comparison page's equation samples, ∑ and the signs + − = stand about as large as
  Cambria Math's, by eye: no sign visibly smaller in its box, and ∑ in a displayed equation within
  about a sixth of Cambria Math's height.

### The check of draft 1

`math_ink.py` on draft 1 with the arguments above exits 1: of the 65 signs, 30 pass, 19 fail and
16 are gaps; of 354 slots, 185 pass, 39 fail and 130 are gaps. This is after one fix of the check,
made after its first run and before these counts: where the face has no construction of a
character (STIX Two Math does not grow it, such as U+29FC), the first run found no glyph in its
base slot, where the face's own glyph of the character belongs; the base slot is now that glyph,
which only the borrowed font's glyph of the character can stand in for. The first run counted 51
failing slots and 127 gaps.

- B1 holds. The 19 failing signs are Caladea's: + < = > ¬ ± × ÷ − ∑ ≈ ≤ ≥ (+ 0.68 and 0.65, − 0.67
  and 0.82, = 0.69 and 0.73, ± 0.68 and 0.70, ∑ 0.70 and 0.73), the four arrows ← ↑ → ↓ and ↔
  (0.43 across), and ∮ from STIX Two Math at 1.001 (1.28 wide).
- B2 holds for ∑, whose slots 2 to 4 are gaps (0.70, 0.46, 0.32 along), and holds in part for ∫:
  slot 1 (0.71 along) fails, slot 3 (0.73) is a gap, as STIX Two Math's integral parts are more
  than 0.25 off across. It fails for the parentheses: their slots 1 to 7 pass, but the base slot,
  Caladea's own parenthesis, is 0.72 as wide as Cambria Math's and fails, as do the braces' (0.63);
  STIX Two Math's at 0.950 meet the limits. Draft 2 as planned keeps Caladea's delimiters, so P8
  would fail there.

### Change after the check of draft 1

Made before draft 2 is built: the 7 characters that grow taller in both Cambria Math and STIX Two
Math and that Caladea or Noto Serif draw, ( ) [ ] { } and ‖, also take STIX Two Math's glyph, so
that each construction's base and variants come from one font. `replaces` has 34 characters.

P8 for the delimiters is now: the base slots of ( ) [ ] { } pass, and their larger slots pass as in
draft 1 (the braces' largest is a gap). The other predictions stand. Of the slots, I expect none to
fail and between 120 and 160 gaps.

### The first build of draft 2

Built with the epoch of draft 1 after a new measure, which found no device rows (P10's first
part holds). `math_ink.py` with the arguments above exits 1:

- P7 holds. Of the 65 signs, 45 pass, none fails, and the 20 predicted are gaps. + is 0.94 and
  0.91 of Cambria Math's width and height, − 0.94 and 0.99, = 0.91 and 0.97, ± 0.94 and 0.76, ∑
  1.20 and 1.08; the largest share off of the signs that pass is 0.24.
- P8 fails. Of 354 slots, 193 pass, 19 fail and 142 are gaps. The parentheses' and braces' slots
  pass, but for a gap in the largest or second largest of each. The causes of the 19:
  - ∫'s slot 1 is 1.91 of Cambria Math's height and √'s 1.79: they are STIX Two Math's parts
    assembled, but its shortest assembly of these signs is far longer than the slot. A fault of
    the build: it now assembles only where the parts' shortest assembly is at most 15% longer
    than the slot, and else takes the nearest variant and lists a gap.
  - ⟦ ⟧ ⟪ ⟫ (one slot each) are 1.28 and 1.31 as wide as Cambria Math's: of two STIX Two Math
    variants within 15% of the height, the build took the one nearest in height, and the other has
    Cambria Math's width. The build now takes, of the variants within 15% of the height, those
    nearest in height and width together ("the STIX glyph whose ink size is closest").
  - ∑ ∏ ∐ (slot 1) are 1.31 and 1.35 as wide: STIX Two Math's display glyph, its only variant
    beyond the base glyph, which is in slot 0. The check counted the base glyph as a stand-in,
    which the order rules out ("no glyph twice in one construction unless STIX has no other"). A
    fault of the check, fixed.
  - √ (slots 2 to 5) is 1.40 to 1.46 as wide: the check took the widest of STIX Two Math's parts
    as the width of their assembly, which is the union of the parts. A fault of the check, fixed.
  - ⏞ ⏟ (three slots each) are 0.73 as tall: the check counted STIX Two Math's parts as a stand-in
    for slots that a variant of their size fills, which the order puts first. A fault of the
    check, fixed: the parts count only where no variant is within 15% along.

The limits stay L = 0.25 and A = 0.15.

### Prediction for draft 2 again

Written before draft 2 is built again with these fixes (the same epoch; the math step runs after
the device steps, so the device data stay):

- P8b. `math_ink.py` exits 0: no slot fails, and the signs are as in P7. ∫'s and √'s slot 1 hold a
  STIX Two Math variant, not an assembly, and are gaps or pass.
- P9 to P12 stand.

### Draft 2 again

`math_ink.py` exits 1. The signs are as in P7. Of 354 slots, 196 pass, 2 fail and 156 are gaps;
∫'s and √'s slot 1 hold a STIX Two Math variant (P8b holds for them: ∫'s is a gap at 0.67 of the
height, √'s passes). The 2 that fail are slot 6 of ⟦ and ⟧, 1.275 as wide as Cambria Math's: three
STIX Two Math variants are within 15% of its height, and the build took the one nearest by the sum
of the shares off, 1% in height and 27% in width, over one 7% and 24% off, within both limits. P8b
fails. The build now takes, of the matchings with the most variants within 15% along, one with the
most also within 25% across (`WIDE` in `math_table.py`, the check's L), and then the least sum.

Predicted before draft 2 is built a third time: `math_ink.py` exits 0, with ⟦ and ⟧ slot 6 within
the limits and the other slots and signs as in the run above, give or take a slot of these two
signs.

Added before the sheets of draft 2 were drawn (`math_ink.py` exits 0 on the third build):

- P13. On a sheet of the signs + − = ± < ≤ × ÷ ≠ ≈ ∑ ∫ √ ( { | in Cambria Math, draft 1 and draft 2,
  draft 2's signs fill about as much of their boxes as Cambria Math's, where draft 1's are
  visibly smaller. On a sheet of the taller constructions of ∑ ∫ √ ( { ⟦ in Cambria Math above
  draft 2, draft 2's variants grow from left to right as Cambria Math's do, up to the slots that
  are gaps: ∑'s from slot 2 stay at STIX Two Math's display size, and ∫'s slot 1 repeats its base.

### Draft 2

Draft 2 as built the third time, its face equal byte for byte when rebuilt from its record:

- P8b holds on this build. `math_ink.py` exits 0: of the 65 signs, 45 pass and 20 are gaps (P7's);
  of 354 slots, 198 pass and 156 are gaps, none fails. Of the slots that are no gaps, the largest
  share off is 0.14 along and 0.25 across. Slot 6 of ⟦ and ⟧ is 0.93 and 1.24.
- P9 holds. `outline_check.py` passes all 5,479 glyphs: 383 from Caladea, 1,792 from Noto Serif,
  2,597 from STIX Two Math (the 34 replaced characters among them), 33 assembled slots, 519 copies
  and 155 empty glyphs. The assembled slots' list, `FACE.assembled.tsv`, was not among the build's
  kept lists; it now is, and the draft is built once more for that, with an equal face.
- P10 holds. The compatifont check gives the same items as for draft 1, level `widths`; only the
  counts of differing ink boxes change.
- P11 holds for the third build: rebuilt from its record, the face and the record are equal byte
  for byte. The fourth build, which keeps the assembled list, gives the same face; only its record
  changes. After the rebase onto the main branch with Caladea CF's and Gelasio CF's third drafts
  and the shared reader of `FILE#N` faces (`face_file.py`, which `math_ink.py` now uses), the draft
  is built once more. Predicted before that build: the face is equal byte for byte to the fourth
  build's and only the record's inputs change, as main's new steps and bases do not reach this
  recipe. Predicted before the local checks of the pull request: all 22 pass, `fonts.py check`
  among them, which rebuilds the draft byte for byte. Both hold: the build after the rebase gave
  the same face, and all 22 checks pass (`fonts.py check`: 8 files equal, rebuilt from its record).
- P12 holds for the signs and fails for the large operators. On the comparison page's equation
  sample (rebuilt as lane C built it in F-Office #2532, with draft 2), + − = ± are drawn at Cambria
  Math's size and the spaces around them no longer look wide. But the displayed ∑ is 0.66 of
  Cambria Math's height and 0.79 of its width (draft 1: 0.69), and the displayed ∫ is 0.64 of its
  height (draft 1: 0.69). The layout engine takes the ∑ of Cambria Math's slot 2 and the ∫ of its
  slot 1, and both slots are gaps: STIX Two Math's largest ∑ (its display glyph) is 0.66 of slot 2
  and it has no ∑ parts; its two ∫ glyphs are 0.67 and 1.65 of slot 1, and its shortest ∫
  assembly about 1.9. One uniform factor with STIX Two Math's own glyphs and parts cannot give a
  display ∑ or ∫ of Cambria Math's size.
- P13 holds. Draft 2's signs fill their boxes about as Cambria Math's; draft 1's are visibly
  smaller. The constructions grow from left to right as Cambria Math's, up to the gaps (∑ from
  slot 2 at STIX Two Math's display size, ∫'s slot 1 its base again). Drawn large, the assembled
  radicals show faint seams where the parts' stems meet, from the rounding of each part at 0.950.

## The display operators and the middles of the signs

### Approval

On the comparison page, draft 2's displayed ∑ stood 0.66 of Cambria Math's height and ∫ 0.64,
and + − = ± sat lower than Cambria Math's. The watch asked Onur on 2026-11-28 "Should G do step
1, and do you allow step 3?", and he answered "yes":

- step 1: "G looks for another open math font, such as Libertinus Math or one of the TeX Gyre
  math fonts, that has a ∑ and a ∫ of the right size. These come in at that font's own single
  factor, so the current rule allows it."
- step 3: "You allow G to move the borrowed signs up to Cambria Math's middle line. That is a
  move with no change of shape, like the Arabic moves you allowed."

He did not approve a second factor for ∑ ∏ ∫ alone.

### Measured

F-Office draws an n-ary operator in a display with the first variant of its construction whose
size is at least the table's `DisplayOperatorMinHeight`, and centers its ink on the math axis.
Caladea Math CF keeps Cambria Math's sizes, so it draws the same slot: slot 2 of ∑ ∏ ∐ ⋀ ⋁ ⋂ ⋃
and of ⨀ to ⨉, slot 1 of the nine integrals ∫ to ∳, 26 operators in all.

25 faces of math fonts were measured, each at its own factor from `borrowed_scale.py` with the
recipe's command and CODES, against those 26 slots, with the limits of `math_ink.py` (15% along,
25% across): STIX Two Math, Noto Sans Math, Libertinus Math, Fira Math, XITS Math,
Garamond-Math, Asana Math, Erewhon Math, Euler Math, Lete Sans Math, Latin Modern Math, the five
TeX Gyre math fonts, New Computer Modern Math (Regular, Book and Sans), Concrete Math, KpMath and
KpMath Sans, XCharter Math, IBM Plex Math and GFS Neohellenic Math.

- Asana Math (0.937) has ∑ ∏ ∐ ⋃ ⨉ within them: ∑ 0.95 along and 1.15 across, ∏ and ∐ 0.95 and
  1.23, ⋃ 1.09 and 1.17, ⨉ 0.94 and 1.05.
- KpMath (0.949) has all nine integrals within them: 0.92 along, 0.85 to 1.01 across. Asana Math
  has eight of them (not ∫); the TeX Gyre fonts have them too, but they are under the GUST Font
  License, not the SIL Open Font License.
- No font has ⋀ ⋁ ⋂ ⨃ ⨄ ⨅ ⨆ ⨇ ⨈ within them (the nearest are KpMath's, 0.80 along) nor ⨀ ⨁ ⨂
  (Asana Math's, 1.151 along, just beyond 15%).

Of the 72 signs (the 65 of the factor and the 7 delimiters), Cambria Math centers 29 on its math
axis; draft 2 has them about 82 units of 2048 lower, as STIX Two Math's axis at 0.950 is 502
against 585. The other 43 sit off the axis in Cambria Math too (¬ 273 units below it, ∑ 84 below,
the delimiters 90 below, the arrows ↑ ↓ 148 above), so the move goes to the middle of Cambria
Math's ink of each sign, which for the 29 is the axis.

### Plan

1. `borrowed_glyphs.py --center` moves each of the 72 signs of STIX Two Math up or down by one
   amount for its glyph, so that the middle of its ink is the middle of Cambria Math's ink, and
   centers it across as the replaced signs are; the list gives the move as a seventh field, and
   `outline_check.py` allows exactly that move.
2. `math_table.py --display` takes the display slot of each of the 26 operators from the first
   display font (KpMath, then Asana Math) with a glyph within 15% along and 25% across, where
   STIX Two Math's is not; those fonts give no other glyph. KpMath's CFF outlines are drawn as
   quadratic curves within one unit, as step 0 does for Caladea.
3. `math_ink.py --center 0.002` checks each sign's middle against Cambria Math's sign, and
   counts a display slot as reachable when a display font's glyph would fit.
4. The device data are measured again, as step 2b changes the face.

### Prediction for draft 3

The check of draft 2 with the new arguments exits 1: 14 display slots fail (the 14 above), and
69 of the 72 middles fail (the largest 0.161 em off, ⏟).

- P14. `math_ink.py` on draft 3 (limits 0.25, 0.15, middles 0.002 em) exits 0. The signs keep
  their sizes: 51 pass, 21 are gaps. The middles: 72 pass, the largest off below 0.0005 em
  (half a unit of rounding). The slots: 212 pass, none fails, 142 are gaps (the 12 display slots
  above among them), and the largest share off stays 0.138 along and 0.246 across.
- P15. `outline_check.py` passes every glyph: the moved signs as borrowed from STIX Two Math,
  moved up or down, 9 glyphs from KpMath and 5 from Asana Math, and the 33 assembled slots.
- P16. The device data have no rows, as for draft 2.
- P17. The check against Cambria Math 6.99 gives the same items as for draft 2.
- P18. On the comparison page's equation sample, the displayed ∑ is within 10% of Cambria Math's
  height and ∫ within 10%, and + − = sit on the fraction bar's height as Cambria Math's.
- P19. Rebuilt from its record, the face is equal byte for byte.

### Draft 3

Draft 3, built with the device data measured on its own face:

- The first measure of the device data ran without `--epoch`, so it measured a face with another
  time stamp, and the build stopped at step 5 ("measured on another face"). The data, measured
  again with the build's epoch, have no rows as before, and the build then passed.
- P14 holds. `math_ink.py` exits 0: signs 51 pass, 0 fail, 21 gaps (largest off 0.223 in width,
  0.239 in height, as for draft 2); middles 72 pass, 0 fail (largest off 0.000 em, against 69
  failing on draft 2); slots 212 pass, 0 fail, 142 gaps (largest off 0.138 along, 0.246 across).
- P15 holds. `outline_check.py` passes all 5,479 glyphs: 383 from Caladea, 1,792 from Noto Serif,
  2,511 from STIX Two Math as before and 72 from it moved up or down, 9 from KpMath, 5 from Asana
  Math, 33 assembled slots, 519 copies and 155 empty glyphs.
- P16 holds: the device data have no rows.
- P17 holds. The compatifont check gives the same items as for draft 2; only the counts of
  differing ink boxes change (`glyf.xMin` 4,215 against 4,210, its largest difference 493 against
  422, from KpMath's wider integrals).
- P18 holds. On the comparison page's equation sample (rebuilt as for draft 2), the displayed ∑ is
  58 pixels tall against Cambria Math's 61 (0.95; draft 2: 0.66) and the displayed ∫ 40 against 43
  (0.93; draft 2: 0.64). The middle of = sits 1.5 and 2.0 pixels above the middle of the fraction
  bar in the first two lines, against 1.5 and 2.0 with Cambria Math and 0 and 0.5 with draft 2.
- Predicted before the local checks of the pull request: all 22 pass, `pytest` with a coverage of
  at least 94%, and `fonts.py check` gives the face and the record equal, rebuilt from the record
  (P19).
  This holds, and P19 with it: all 22 pass, `pytest` with 253 tests at 94.53%, and `fonts.py
  check` gives 8 files equal.
- The owner approved the notices of the two new fonts on 2026-11-28 ("yeah just add them"): their
  licenses beside them in `bases/`, their copyright lines in the font's `OFL.txt`, and their
  credits in `FONTLOG.txt` and `README.md`. Predicted before the local checks of that commit, as
  the build reads no license file of a borrowed font: all 22 pass again, with the same counts.
  This holds.
- Main moved on (Sindar CF's drafts 3 to 6, with `borrowed_glyphs.py --only`), so the branch was
  rebased onto it and draft 3 is built once more, as its record named the tools of the branch
  before the rebase. Predicted before that build: the face is equal byte for byte to draft 3's
  (`8bb565a3`), and only the record's inputs change, as `--only` does not reach this recipe; then
  all 22 local checks pass.
  Both hold: the face is equal and only `BUILD.toml` changed, and all 22 pass (`pytest` 255 tests
  at 94.53%, `fonts.py check` 8 files equal). Merged as pull request 45.

The display slots, the ink of draft 3's glyph over Cambria Math's (along / across), and draft 2's:

| Operator | Font | Draft 3 | Draft 2 |
| --- | --- | --- | --- |
| ∑ | Asana Math | 0.95 / 1.15 | 0.66 / 0.80 |
| ∏ ∐ | Asana Math | 0.95 / 1.23 | 0.66 / 0.87 |
| ⋃ | Asana Math | 1.09 / 1.17 | 0.74 / 0.83 |
| ⨉ | Asana Math | 0.94 / 1.05 | 0.74 / 0.77 |
| ∫ to ∳ | KpMath | 0.92 / 0.85 to 1.01 | 0.67 / 1.03 to 1.26 |
| ⋀ ⋁ ⋂ ⨀ to ⨈ | STIX Two Math | as draft 2 (gaps) | 0.72 to 0.74 |

The middles of the signs, off Cambria Math's sign in em: + − = → −0.040 on draft 2, 0.000 now;
± −0.020; ¬ 0.084; ∑ 0.009; ( 0.014; all 0.000 on draft 3.

## Draft 4: the n-ary operators at Cambria Math's height

On the comparison page, the owner wrote on 2026-11-28: "btw i still see some shift in [the
comparison page] vertically, in Equations example", and "also summation sign seems a bit too
bold". The watch measured the equation sample: the quadratic formula's line matches, but the ∑
line is 5 pixels shorter than with Cambria Math (its bottom at 218 against 223) and the ∫ line 4
pixels shorter, so the det and sin lines below sit 10 pixels high. Onur answered "y" to the
watch's "Fix I recommend: let each large display sign (∑, ∏, ∫ and the others) get its own scale
factor, the same in width and height so the shape does not stretch, that makes it exactly as tall
as Cambria Math's sign. G then takes each sign from the open font whose strokes, at that size, are
closest to Cambria Math's thickness. That makes every equation line exactly as tall as in Word, so
nothing below moves, and it gives a lighter ∑. This is the second factor that I asked about
before, now limited to the large display signs. Should G do it?". `AGENTS.md` records the
exception.

### Measured

- F-Office's math layout takes an operator's height from the box of its glyph's points, control
  points too (the `glyf` box), not from its `MATH` sizes: it centers a large operator on the math
  axis by that box and sets its limits on the box's top and bottom. A display draws the display
  variant, a line the operator's own glyph. So each of these two glyphs of the 26 operators, 52 in
  all, must have the bottom and the top of Cambria Math's box of the same slot, within one unit.
- The stroke of a glyph is measured as twice its area over the length of its outline, which is
  the mean width of its strokes, after the glyph is scaled to Cambria Math's height. Draft 3's
  displayed ∑ (Asana Math's) has strokes about 1.5 times Cambria Math's at that height; that is
  the bold ∑ that the owner saw.
- The fonts measured are the math fonts under the SIL Open Font License with serifs, as Cambria
  Math has: STIX Two Math, XITS Math, KpMath (Light, Regular, Semibold, Bold), Garamond-Math,
  XCharter Math (Regular, Bold), Erewhon Math (Regular, Bold), Concrete Math and Asana Math. Each
  glyph of each operator, its own and its variants, is scaled to each of the 52 heights.
- Width: Cambria Math's displayed ∑ is 2,510 units wide in an advance of 2,715, so a glyph much
  wider than Cambria Math's runs into the summand. A glyph more than 25% wider or narrower than
  Cambria Math's at its height (the check's L) is left out, by its point box.
- To take few fonts, each glyph comes from the first font in the recipe's order with a glyph
  within 10% of Cambria Math's stroke (the recipe's `weight`), and of that font the glyph nearest
  in stroke. Where no glyph is within 10%, the nearest in stroke is taken and listed as a gap.
  The order puts the fonts with the most glyphs within 10% first: STIX Two Math, KpMath, KpMath
  Semibold, KpMath Bold, Garamond-Math, XCharter Math, XCharter Math Bold. XITS Math, Erewhon Math
  and Concrete Math are not needed, and Asana Math no longer gives a glyph.
- This takes 16 glyphs from STIX Two Math, 10 from KpMath, 10 from KpMath Semibold, 5 from KpMath
  Bold, 5 from Garamond-Math, 4 from XCharter Math and 2 from XCharter Math Bold. Two are beyond
  10%: the displayed ∑ (Garamond-Math's, strokes 0.870 of Cambria Math's, 1.212 as wide; KpMath's
  displayed ∑ has 0.965 but is 1.29 as wide) and the own glyph of ∱ (XCharter Math's, 0.870).

### Plan

1. `math_table.py --nary` draws the 52 glyphs: each the chosen glyph scaled on both axes by its
   own factor, written with six decimals, so that its box is as tall as Cambria Math's, centered
   across on Cambria Math's box and moved up onto its bottom. It lists each in `FACE.nary.tsv`
   (the font, the glyph, the factor and the two moves); the operator's own glyph replaces the
   one of step 2b in place.
2. `outline_check.py --nary` checks each of them as that glyph at its listed factor and moves.
3. `math_ink.py --nary --weight 0.1` checks each of the 52: the bottom and the top of its box
   within one unit of Cambria Math's, and its stroke within 10%. A stroke beyond 10% fails where
   a `--nary` font's glyph would be within it and within 25% across, and is a gap otherwise. The
   26 operators leave the middles rows, as their own rows replace them.
4. The recipe drops `display` and Asana Math, and adds KpMath's Semibold and Bold, Garamond-Math
   (CTAN 2022-01-03) and XCharter Math's Regular and Bold (CTAN 0.77) as `nary` fonts, without
   one factor; their outlines are CFF, drawn as quadratic curves within one unit.

### Prediction for draft 4

Limits, committed before the build: the box of each n-ary glyph within 1 unit of Cambria Math's
at the bottom and the top; its stroke within 0.10 of Cambria Math's; 0.25 across; the other limits
as for draft 3.

- P20. `math_ink.py` on draft 3 with the new arguments exits 1: all 52 n-ary glyphs fail by the
  box.
- P21. `math_ink.py` on draft 4 exits 0. The n-ary rows: 50 pass, 0 fail, 2 gaps (the displayed ∑
  and the own glyph of ∱); bottom 0 and top at most 1 unit off, the stroke at most 0.130 off
  (the gaps). The signs: 0 fail and at most 21 gaps. The middles: 46 pass, the largest off below
  0.0005 em. The slots: 0 fail.
- P22. `outline_check.py` passes all 5,479 glyphs: the 52 n-ary glyphs (16 from STIX Two Math, 10
  from KpMath, 10 from KpMath Semibold, 5 from KpMath Bold, 5 from Garamond-Math, 4 from XCharter
  Math, 2 from XCharter Math Bold), 46 signs moved up or down from STIX Two Math, and none from
  Asana Math.
- P23. Step 2b gives the same face as for draft 3, so the device data of draft 3 stay valid and
  the build passes with them unchanged.
- P24. The check against Cambria Math 6.99 gives the same items as for draft 3; only the counts of
  differing ink boxes change.
- P25. On the comparison page's equation sample, each line below the ∑ and the ∫ lines has the
  same ink rows as with Cambria Math (0 pixels off), and the ∑ and ∫ lines' own top and bottom
  rows are within 1 pixel of Cambria Math's (the ink lies inside the point box, which alone is
  equal).
- P26. Rebuilt from its record, the face is equal byte for byte.

### Draft 4

Draft 4, built with draft 3's device data:

- P20 holds. `math_ink.py` on draft 3 with the new arguments exits 1: all 52 n-ary glyphs fail by
  the box (the largest off 1,523 units at the bottom), and draft 3's displayed ∑ has strokes 1.450
  times Cambria Math's.
- P21 holds. `math_ink.py` on draft 4 exits 0: n-ary 50 pass, 0 fail, 2 gaps (the displayed ∑ and
  the own glyph of ∱, both 0.130 thinner than Cambria Math's); every bottom 0 units off and every
  top at most 1; the largest stroke off among the passes 0.099. The signs: 66 pass, 0 fail, 6
  gaps (draft 3: 51 and 21), as the operators now have Cambria Math's height. The middles: 46
  pass, the largest off 0.000 em. The slots: 247 pass, 0 fail, 107 gaps (draft 3: 212 and 142).
- P22 holds. `outline_check.py` passes all 5,479 glyphs: the 52 n-ary glyphs as predicted, 2,499
  from STIX Two Math and 46 from it moved up or down, 1,792 from Noto Serif, 383 from Caladea, 33
  assembled slots, 519 copies and 155 empty glyphs.
- P23 holds: the build passes with draft 3's device data unchanged.
- P24 holds. The compatifont check gives the same items as for draft 3; fewer ink boxes differ
  at the bottom and the top (`glyf.yMin` 3,550 against 3,576, `glyf.yMax` 4,433 against 4,456).
- P25 fails. On the comparison page's equation sample, the ∑ with its limits is now as tall as
  Cambria Math's (101 rows, the ∑ itself 61), and the lines below sit 6 pixels high (draft 3: 10).
  The rest comes from glyphs that are not n-ary operators: the radical of the first line, STIX
  Two Math's variant at 0.908 of Cambria Math's height (within the slot limit of 15%), sets that
  line's baseline 2 pixels high, which every line below takes; on the ∫ line, the ∞ of the limits
  (Caladea's ∞, 0.69 of Cambria Math's height, as Cambria Math draws ∞ with Cambria's outline)
  makes the line 2 pixels shorter above and 2 below. The ∑, det and sin lines are as tall as
  Cambria Math's.
- P26 holds: rebuilt from its record, the face is equal byte for byte.

The equation sample's lines, the rows of their ink (Cambria Math, draft 3, draft 4):

| Line | Cambria Math | Draft 3 | Draft 4 |
| --- | --- | --- | --- |
| quadratic formula | 12 to 93 | 13 to 92 | 13 to 92 |
| ∑ | 123 to 223 | 121 to 218 | 121 to 221 |
| ∫ | 252 to 303 | 247 to 294 | 250 to 298 |
| det | 333 to 395 | 323 to 385 | 327 to 389 |
| sin | 425 to 458 | 415 to 448 | 419 to 452 |

Predicted before the local checks of the pull request: all 22 pass, `pytest` with a coverage of at
least 94%, and `fonts.py check` gives the face and the record equal, rebuilt from the record.
This holds: all 22 pass, `pytest` with 262 tests at 94.31%, `cargo llvm-cov` at 96.14% of lines,
and `fonts.py check` gives 8 files equal.

Predicted before F-Office's checks with draft 4 pinned: its test of an equation set in Caladea Math
CF where Cambria Math is missing passes (P27); and the aggregate gate on word-win passes with 0 of
its documents different, as the suite draws with the target fonts, not the open fonts (P28).

Predicted after rebasing onto `main` and adding the approved license and credit notices for KpMath
Semibold and Bold, Garamond-Math and XCharter Math: all local checks and `fonts.py check
caladea-math-cf` pass, and the face rebuilds equal byte for byte (P29). This held: all local checks
passed (278 pytest tests at 94.34%), and `fonts.py check caladea-math-cf` found 8 files equal.

## Draft 5: radical variants at Cambria Math's height and ∞ from STIX Two Math

On 2026-11-29 the owner approved both exceptions for the remaining 6 px shift on the equation
sample ("you can do all those, allowed. continue to finish all font work"): scaling the
non-assembled vertical variants of `√` (U+221A, slots 0, 1 and 2) to Cambria Math's exact point
box height by the same uniform factor and stroke selection as the n-ary operators
(`--radicals U+221A`), and taking `∞` (U+221E) from STIX Two Math at its existing factor 0.950,
centered on Cambria Math's ink.

### Prediction for draft 5

Committed before measuring and building draft 5:

- P30. `math_ink.py` with `--radicals U+221A` and `--signs ...U+221E` exits 0. `nary` has 55
  glyphs (52 n-ary plus 3 radical slots): 53 pass, 0 fail, 2 gaps (the same two stroke misses as
  draft 4), with every bottom 0 units off and every top at most 1; `U+221E` passes both `signs`
  and `middles`; `slots` rises from 247 to 250 pass, 0 fail, 104 gaps as `U+221A` slots 0, 1 and
  2 pass.
- P31. `outline_check.py` passes all 5,479 glyphs, with 55 exact-height glyphs (3 new for `√`:
  STIX Two Math slot 0, KpMath slots 1 and 2) and `∞` from STIX Two Math centered vertically.
- P32. Re-measuring device data finds no new device rows (`deltas`, `ltsh`, `hdmx`), only the new
  face digest for step 2b's `∞`.
- P33. The compatifont check against Cambria Math 6.99 gives the same items as draft 4.
- P34. On the comparison page's equation sample, every line's ink rows match Cambria Math's within
  0 to 1 px with 0 px vertical drift on the lines below (quadratic formula, ∑, ∫, det, sin).
- P35. `fonts.py check caladea-math-cf` rebuilds draft 5 equal byte for byte from its record.

### Result of draft 5

- P30 holds in part (better on `nary`, one slot different): `math_ink.py` exits 0. `nary` has 55
  glyphs (52 n-ary plus 3 radical slots): 53 pass, 0 fail, 2 gaps (displayed ∑ and own ∱), every
  bottom 0 units off and every top at most 1, largest stroke off among passes 0.099. `U+221E`
  passes `signs` (54 pass, 0 fail, 5 gaps) and `middles` (32 pass, 0 fail, 0 gaps, largest off
  0.000 em). `slots` rises from 247 to 249 pass, 0 fail, 105 gaps (U+221A slots 0, 1 and 2 all
  pass; slot 0 had already passed). Note: the first build skipped slot 2 because STIX's assembly
  reaches its size even though `picks` picked a single STIX glyph; fixing `exact_slots` to weigh
  single-variant radical slots weighed slot 2 as `KpMath sqrt.v3`.
- P31 holds: `outline_check.py` passes all 5,479 glyphs (`STIX Two Math` 17 exact-height,
  `KpMath` 12, `KpMath Semibold` 10, `KpMath Bold` 5, `Garamond-Math` 5, `XCharter Math` 4,
  `XCharter Math Bold` 2; `STIX Two Math` borrowed 2,497 + 46 centered; `Noto Serif` 1,792;
  `Caladea` 382; assembled 33; copies 519; empty 155). The glyph sheet of `∞` and `√` slots 0 to
  2 was inspected visually and matches Cambria Math's height, placement and weight.
- P32 holds: re-measuring device data with F-Office's xtask at `39097fcc96` found 0 new rows,
  only the updated face digest after step 2b's `∞`.
- P33 holds: the compatifont check against Cambria Math 6.99 gives the same items as draft 4
  (`glyf.yMin` 3,549 vs 3,550, `glyf.yMax` 4,432 vs 4,433).
- P34 holds: on the Equations sample rendered at 150 dpi with F-Office (`word-win`), all five
  lines match Cambria Math with 0 px vertical drift:

| Line | Cambria Math (150 dpi) | Draft 5 (150 dpi) | Delta (top / bottom) |
| --- | --- | --- | --- |
| quadratic formula | 12 to 76 | 12 to 76 | 0 / 0 |
| ∑ | 98 to 177 | 98 to 177 | 0 / 0 |
| ∫ | 200 to 240 | 199 to 240 | -1 / 0 |
| det | 262 to 312 | 262 to 311 | 0 / -1 |
| sin | 334 to 361 | 334 to 361 | 0 / 0 |

Predicted before the full local checks of PR #57: all Rust and Python checks, `slophammer-rs`,
`slophammer-py`, `cover.py --check`, `fonts.py size`, `compatifont verify`, and `fonts.py check
caladea-math-cf` (P35) pass.

## Gaps

What Caladea Math CF lacks against Cambria Math, as `math_table.py` lists it
(`FACE.math-gaps.tsv`) and the check finds it:

- 135 unmapped characters, each listed with its reason in `compatifont.toml`.
- Taller constructions for U+2044, U+2045, U+2046, U+29FC and U+29FD, and wider ones for U+0306,
  U+0333, U+033F, U+20E9, U+2906, U+2907 and four glyphs without a character: STIX Two Math does
  not grow these signs. U+20D0 and U+20D1 grow by their variants only, without an assembly.
- The dotless form of U+2071, and the `flac` and `dtls` forms of the glyphs above.
- The flattened accents (`flac`) are copies of the accents and are not flatter.
- The variants and parts from STIX Two Math keep its heights and places above the baseline, as
  F-Office centers a grown sign on the math axis by its ink; only the 72 signs themselves move
  onto the middles of Cambria Math's signs (draft 3).
- The displayed ∑ and the own glyph of ∱ have strokes 0.130 thinner than Cambria Math's: no
  open math font measured has one within 10% and 25% across. 5 of the 59 signs and 105 of the
  354 variant slots are gaps of `math_ink.py` (draft 5 above).
- The other non-radical, non-n-ary variants keep the heights of STIX Two Math's glyphs, within
  15% of Cambria Math's.
- At 0.950 the math letters from STIX Two Math stand about 6% smaller than Cambria Math's.
- The `GSUB` has no features other than `ssty`, `flac` and `dtls`, as Caladea CF has none.
