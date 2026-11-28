# Curunír CF

The open font in the place of Courier New, built like Caladea CF: each glyph an outline of an open
base, at Courier New's advances and line values. The watch asked for it on 2026-11-28, since
Courier New is the font of the most documents that no open font replaces after Cambria.

## Name

The owner chose the name Curunír for the open font of Courier New in the table of names of
2026-11-25, and on 2026-11-28 said to use it: "Note that we already chose some names, like Courier
already had a name, so you can use it. Like from Lord of the Rings, the ones from before." The
family is Curunír CF. File names, PostScript names and the crate take the plain spelling Curunir,
since a PostScript name holds printable ASCII only (`tools/build/names.py`).

## Bases

| Part | Base | License | Reserved font names |
| --- | --- | --- | --- |
| Latin, Greek, Cyrillic, Hebrew, digits, punctuation | Cousine, googlefonts/cousine (commit c0fbdb4384) | SIL Open Font License 1.1 | none |
| Further Latin, Cyrillic and Greek of the upright faces | Noto Sans Mono (notofonts/latin-greek-cyrillic), at one factor per style | SIL Open Font License 1.1 | none |

Two open fonts have Courier New's advances: Cousine and Liberation Mono 2.x. Against the target's
Courier New, both map the same 2,256 characters of each upright face, and both give the same
advances: every Latin character's advance is Courier New's, and the 202 that differ in each face
are combining marks and modifiers that the base draws with no advance and Courier New at the full
advance of 1229 units (`examples/cousine/checks/`, `examples/liberation-mono/checks/`). Their
outlines are the same design; 2,231 of the 2,274 characters that both map in the Regular have the
same outline.

Curunír CF takes Cousine. Liberation Mono 2.x is under the OFL with the reserved font name
"Liberation", and its license also names Cousine as a reserved font name of the digitized data;
Cousine's own release reserves no name. Cousine is also the third font of the family whose Arimo
and Tinos are the bases of Arimo CF and Tinos CF. Cousine's faces have TrueType outlines at 2048
units per em, so the build needs no step 0.

## Characters that Cousine lacks

The target's Courier New maps 924 characters more than Cousine in the Regular and the Bold, and 166
more in each italic face: Arabic in the upright faces, Armenian in all four, and some Latin,
Cyrillic, Greek and symbols. Noto Sans Mono gives those that it has, at one factor per style, the
median over the characters that it gives of Courier New's ink height over Noto Sans Mono's
(`tools/borrowed_scale.py`):

| Style | Characters from Noto Sans Mono | Factor | Quartiles |
| --- | ---: | ---: | --- |
| Regular | 64 | 0.800 | 0.787 to 0.814 |
| Bold | 64 | 0.829 | 0.818 to 0.838 |

Noto Sans Mono has no italic faces, so the italic faces borrow nothing: a recipe's borrowed font
now gives a style nothing when its factor for that style is "none". Upright letters in an italic
face would look wrong, and a program takes the characters from another font.

The other characters stay unmapped: the Arabic and its marks and punctuation, the Armenian, the
Latin ligatures U+FB00 and U+FB03 to U+FB06, and a few symbols. An Arabic base and Armenian are
later work.

## Prediction of the check of the first draft against Courier New

Written before the build, from the check of Cousine against the same Courier New files
(`examples/cousine/checks/`) and the checks of Arimo CF and Caladea CF. Courier New has one version
in all four faces, so the check runs once.

| Item | Predicted result | Rejected when |
| --- | --- | --- |
| `hmtx.advanceWidth` | equal | any shared character's advance differs |
| the line values of `hhea` and `OS/2`, the other `OS/2` and `post` values that `open_draft.py` takes, `post.italicAngle`, `post.isFixedPitch` | equal | another value differs |
| `OS/2.ulCodePageRange` | differs: the second range of the Regular and the Bold, which the draft does not take | equal |
| `gasp`, `VDMX` | equal | differs |
| `hdmx`, `LTSH`, `kern`, `MATH`, `vhea`, `vmtx`, `VORG` | absent | either face has one |
| `GPOS.kern` | equal | differs |
| `cmap` | subset, 2,052 missing characters: 860 in the Regular and the Bold each, 166 in each italic face | another result or count |
| `glyf` boxes, `GSUB`, `GPOS` | differs | equal |

The level of the whole font is then "widths", as for Arimo CF and Caladea CF.

## Result of the first draft

The check gives the level "widths", and every predicted item holds: every advance is Courier New's
in all 9,152 places, `gasp`, `VDMX` and `GPOS.kern` are equal, the font has no `kern` table, as
Courier New has none, and 2,052 characters are missing. The outline check passes in each face:
every glyph from Cousine only moved sideways, and in the Regular and the Bold 64 glyphs from Noto
Sans Mono at their style's factor.

The glyph sheets show a fault that the numbers do not. Steps 2 and 5 of the build move each glyph
toward Courier New's ink: its left edge to Courier New's left side bearing, then to its best cover
of Courier New's ink. For Arimo and Arial, one design, the moves are small. Cousine is another
design: its letters are wider than Courier New's thin ones, and Courier New's italic letters stand
far right in their advance. The moves take the ink of many glyphs out of their advance, into the
next character's: the percent sign by 196 units past its advance in the Regular, the italic
parenthesis by 221, while Cousine draws both inside it. Counted as the glyphs whose advance is
Cousine's and whose ink lies more than 2 units further outside the advance than Cousine's own
glyph: 215 in the Regular, 315 in the Bold, 1,414 in the Italic and 1,561 in the Bold Italic, by
up to 558 units.

A new step after the moves, `tools/build/base_places.py`, which the recipe asks for with
`places = "base"`, puts each glyph whose advance is Cousine's back at Cousine's place. Cousine was
drawn for these advances, so its own places keep every glyph inside its advance. A combining mark,
which Cousine draws with no advance and Courier New with the full advance, and a glyph from Noto
Sans Mono keep the place that the moves gave them. The step runs after the device steps, so the
device data stay valid. The other way, to limit each move so that no ink leaves the advance, would
keep the glyphs nearer to Courier New's ink but give a spacing that neither font has.

## Prediction of the check of the second draft

Written before the second draft is built:

| Item | Predicted result | Rejected when |
| --- | --- | --- |
| glyphs whose advance is Cousine's and whose ink lies more than 2 units further outside the advance than Cousine's glyph | none in each face | any |
| every item of the check against Courier New, its level and the 2,052 missing characters | as in the first draft | another result or count |
| the outline check | passes in each face | any glyph fails |

## Result of the second draft

The step moved each glyph whose advance is Cousine's back to Cousine's place, and no such glyph's
ink now lies further outside its advance than Cousine's own, in any face, as predicted. The
outline check passes in each face. The check against Courier New gives the level "widths", every
item has the result of the first draft, and 2,052 characters are missing. The prediction fails in
two counts that it named: the glyphs whose ink box differs from Courier New's at the left rose from
8,650 to 9,014 places, and at the right from 8,966 to 9,062, since the glyphs left Courier New's
places for Cousine's. The prediction should have expected that.

The glyph sheets now show only the 202 glyphs whose advance changed: the combining marks and
modifiers that Cousine draws left of their origin with no advance, which the draft draws inside
Courier New's full advance where Courier New's marks stand. The cover draws the Latin, Greek,
Cyrillic and Hebrew evenly spaced.

The borrowed sheets show one limit. Noto Sans Mono draws a few letters with a wider advance than
its other glyphs, and at one factor their ink is 1,470 to 2,070 units wide, more than Courier
New's advance of 1229: in the Regular 9 of the 64 borrowed glyphs reach past the advance by 136 to
708 units, in the Bold 11, by up to 688 units: letters of the Cyrillic Supplement,
two currency signs and U+FFFC. Only a scale of their own, which the outline rule forbids, or
another source would make them fit. They stay, since their advance is Courier New's.

The description lists the 924 characters that the draft leaves unmapped, in 64 entries, with their
reasons: the Arabic, the Armenian and the symbols that neither base maps, and in the italic faces
the characters that only Noto Sans Mono's upright faces draw.

## Gaps filled from more open fonts

The watch gave lane C the gaps of the open fonts outside Arabic on 2026-11-28, from the owner:
best effort from OFL bases, with one uniform factor per borrowed font and style. Outside Arabic,
the second draft leaves 102 characters of each upright face unmapped and 166 of each italic face:
the Armenian, five Latin ligatures, the baht sign, U+20C1 and U+F301 in every face, and in the
italics the 64 Greek, Cyrillic and Latin characters that Noto Sans Mono draws in upright faces
only. Lane B does the Arabic.

The owner allowed on 2026-11-28 that the italic faces take the glyphs of a font with upright faces
only slanted by the font's one recorded angle ("ok yes"). Cousine has italic faces, so the angle is
Courier New's own: `tools/slant_angle.py` fits its Regular to its Italic and its Bold to its Bold
Italic best at 12 degrees, and Courier New declares 12. The third draft takes, after Noto Sans
Mono, which the italics now take slanted:

| Borrowed font | Gives | Factor by style |
| --- | --- | --- |
| Noto Sans Armenian | the 94 Armenian letters, punctuation, ligatures and the dram sign, slanted in the italics | 0.816, and 0.843 in the bold faces, over the 94 |
| Noto Sans | the Latin ligatures U+FB00 and U+FB03 to U+FB06 | 0.817, 0.839, 0.817, 0.836, over every character that both map |
| Gelasio | the baht sign U+0E3F | 0.818, 0.850, 0.825, 0.842, over every character that both map |

Noto Sans gives five characters, and over them `tools/borrowed_scale.py` measures 0.801 and 0.828
in the upright faces but 0.610 and 0.630 in the italics, where Noto Sans's italic f descends below
the baseline and Courier New's does not. That is a difference of design, so its factor is the
median over every character that Courier New and Noto Sans both map (`--shared`), as for Gelasio,
which gives one. No open font among the bases maps U+20C1, and U+F301 is a character of the
Private Use Area, whose meaning only Courier New defines; both stay unmapped.

Each borrowed glyph keeps Courier New's advance of 1,229 units. Noto Sans Armenian and Noto Sans
are proportional: at their factors 12 of the 94 Armenian glyphs, the five Armenian ligatures among
them, and 3 of the five Latin ligatures have ink wider than that advance.

## Prediction of the third draft

Written before the third draft is built:

| Item | Predicted result | Rejected when |
| --- | --- | --- |
| `cmap` against Courier New | missing 1,524 characters over the four faces, against 2,052: the Arabic and U+20C1 and U+F301 in each face | another count |
| the description's `not_covered` | the Arabic entries, U+20C1 and U+F301 | another character left |
| every other item | the second draft's result | another result |
| the level | "widths" | another level |
| `outline_check.py` | every glyph passes, Noto Sans Mono's and Noto Sans Armenian's against their faces of step 2a, slanted in the italics | any glyph fails |
| the borrowed sheets | the Armenian at Courier New's height and slant, at least 47 of the 94 glyphs within 150 units of Courier New's ink box on every side; the 12 wide Armenian glyphs and 3 Latin ligatures reach past the advance | fewer than 47, or a glyph visibly off Courier New's height or slant |

## Result of the third draft

The third draft is built from the recipe above, with device data that F-Office's `xtask` at
907bf33c6c measured. Every row of the prediction held.

- The check against Courier New finds 1,524 characters missing over the four faces, against
  2,052, as predicted: in each face the same 760, the Arabic and U+20C1 and U+F301. The
  description lists them in 40 entries, and the 24 entries of the Armenian, the ligatures, the
  baht sign and the italics' letters are gone. The Armenian is equal in `GSUB` and `GPOS`, every
  other item keeps the second draft's result, with 9,680 glyphs compared where it compared 9,152,
  and the level stays "widths".
- `outline_check.py` passes every glyph of the four faces: the 64 glyphs of Noto Sans Mono and
  the 94 of Noto Sans Armenian against their faces of step 2a, slanted in the italics, the 5 of
  Noto Sans and the one of Gelasio at their factors, and Cousine's as before.
- The borrowed sheets of the Regular, Italic and Bold Italic show the Armenian at Courier New's
  height and, in the italics, at its slant, with Noto Sans Mono's letters slanted beside it.
  Within 150 units of Courier New's ink box on every side lie 49 of the 94 Armenian glyphs in the
  Regular, 52 in the Bold, 59 in the Italic and 63 in the Bold Italic. Some Armenian punctuation
  stands off Courier New's places, by up to 497 units for U+055F and 350 for the hyphen U+058A.
- In the Regular, as predicted, 12 Armenian glyphs (up to 2,269 units wide) and 3 Latin
  ligatures (up to 1,429) have ink wider than the advance of 1,229 units; in the Bold 17 and 4,
  in the Italic 16 and 5, and in the Bold Italic 24 and 5. Courier New's own glyphs of the same
  characters are wider than the advance in 1 and 1 of them in the Regular, 29 and 2 in the Bold,
  9 and 5 in the Italic and 36 and 5 in the Bold Italic. Each glyph keeps Courier New's advance,
  so lines break as with Courier New.
