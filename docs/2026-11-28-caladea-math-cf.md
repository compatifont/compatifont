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

## Gaps

What Caladea Math CF lacks against Cambria Math, as `math_table.py` lists it
(`FACE.math-gaps.tsv`) and the check finds it:

- 135 unmapped characters, each listed with its reason in `compatifont.toml`.
- Taller constructions for U+2044, U+2045, U+2046, U+29FC and U+29FD, and wider ones for U+0306,
  U+0333, U+033F, U+20E9, U+2906, U+2907 and four glyphs without a character: STIX Two Math does
  not grow these signs. U+20D0 and U+20D1 grow by their variants only, without an assembly.
- The dotless form of U+2071, and the `flac` and `dtls` forms of the glyphs above.
- The flattened accents (`flac`) are copies of the accents and are not flatter.
- The variants and parts from STIX Two Math keep its heights and places above the baseline. STIX
  Two Math's math axis is about 528 of the draft's units high at 1.001, against Cambria Math's
  585, so some grown delimiters sit a little lower than Cambria Math's around a fraction.
- The `GSUB` has no features other than `ssty`, `flac` and `dtls`, as Caladea CF has none.
