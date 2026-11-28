# Intos Display CF

The open font in the place of Aptos Display, built like Intos CF: each glyph an outline of an open
base, at Aptos Display's advances, kerning and line values. The owner approved it as the font after
Intos CF (2026-11-28, through the watch). F-Office's open fonts plan counts Aptos Display in 44
documents, and Word draws it for the major font of the default template, such as the Title style.

## Bases

| Part | Base | License | Reserved font names |
| --- | --- | --- | --- |
| Latin, Greek, Cyrillic, digits, punctuation | Intos Display (muglug/intos, `bases/intos-display-fef9315c14`), Intos with the change from Aptos to Aptos Display applied by its maker | SIL Open Font License 1.1 | none |

Intos Display is in the same commit of Intos as Intos CF's base, and its maker states the same
claim for the family: text set in Aptos keeps its line breaks and pages
(`examples/intos-display/compatifont.toml`, basis `maker`). The characters that it lacks come from
the borrowed fonts of Intos CF, each at one factor for the font and style, measured again against
Aptos Display.

## Three faces

The target's Aptos Display has three faces: Regular, Bold and Italic. It has no Bold Italic, so
for bold italic text a program draws the Bold face with a slant of its own, at the Bold face's
advances. Intos Display CF has the same three faces and no Bold Italic, so that a program does the
same with it, and Intos Display's own Bold Italic is not used. The build takes a recipe's `styles`
for this, as `fonts.py` already does for a font of kind `merge`.

## The check of Intos Display against Aptos Display

`compatifont check` of Intos Display's Regular, Bold and Italic against the target's Aptos Display
faces (word-win), written to `examples/intos-display/checks/`. The prediction, written before the
check runs:

- **P1.** The level is `widths`: every advance of the three faces is Aptos Display's.
- **P2.** These items are `equal` as well: the kerning of `GPOS`, the `hhea` ascender, descender
  and line gap, the typographic and Windows ascent, descent and line gap of `OS/2`, its x-height
  and cap height, and the underline position and thickness of `post`.
- **P3.** `cmap` is a subset: Intos Display lacks the same 99 characters of Aptos Display in each
  face that Intos lacks of Aptos, 297 in all.
- **P4.** `hdmx`, `VDMX` and `LTSH` are `absent`; `kern` differs, as Aptos Display has a `kern`
  table and Intos Display has none.
- **P5.** `GSUB` and `GPOS` differ, so the level is not `layout`.

Every other item is recorded as the check finds it.

The check (2026-11-28, `examples/intos-display/checks/`):

- **P1 holds.** The level is `widths`: every advance of the three faces is Aptos Display's.
- **P2 holds.** The kerning of `GPOS`, the `hhea`, typographic and Windows line values, the
  x-height and cap height, the underline, the strikeout, the subscript and superscript values,
  the weight, width and selection classes and the italic angle are all equal.
- **P3 holds.** `cmap` is a subset: Intos Display lacks 99 of Aptos Display's characters in each
  face, 297 in all, the same characters that Intos lacks of Aptos.
- **P4 holds.** `hdmx`, `VDMX` and `LTSH` are `absent`, and `kern` differs.
- **P5 holds.** `GSUB` and `GPOS` differ.

Recorded: the glyph boxes, `gasp`, `OS/2` average width, PANOSE and code page ranges differ, and
Intos Display has `vhea` and `vmtx` tables that Aptos Display lacks, as for Intos against Aptos.
