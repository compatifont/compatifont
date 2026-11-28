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
