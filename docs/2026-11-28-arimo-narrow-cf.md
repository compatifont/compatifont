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
