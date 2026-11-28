# Caladea CF

The open font in the place of Cambria, built like Celeborn CF: each glyph an outline of an open
base, at Cambria's advances, kerning and line values. The watch asked for it on 2026-11-28, since
Cambria is the font of the most documents that no open font yet replaces.

## Bases

| Part | Base | License | Reserved font names |
| --- | --- | --- | --- |
| Latin, digits, punctuation | Caladea, the first fonts of huertatipografica/Caladea (commit c45d50451d) | SIL Open Font License 1.1 | none |
| Further Latin, Cyrillic and Greek | Noto Serif (notofonts/latin-greek-cyrillic), at one factor per style | SIL Open Font License 1.1 | none |

Caladea reserves no name, so the font is named Caladea CF by the rule of the other fonts.

Caladea was drawn with Cambria's advances, but the published Caladea of Google Fonts, the last
commit of its repository, is not: its spacing changed in 2019 ("tracking and kerning
adjustments"). Against the target's Cambria Regular, 247 of the 434 characters that both map
differ by more than 20 units of 2048 (the digit one by 393). Two releases keep Cambria's advances,
389 of the 416 shared characters within the rounding of 1000 units per em to 2048, and the rest
symbols and arrows:

- the first fonts of the repository, OFL, with CFF outlines;
- the Chrome OS fonts of 2013, with TrueType outlines, under the Apache License 2.0.

Caladea CF takes the first, so that every base is under the OFL and the font stays one OFL font.
The watch has the choice for the owner (2026-11-28); the second would change only the base and the
license.

## Base faces at 2048 units per em

The base has 1000 units per em and CFF outlines, the other bases 2048 and TrueType. A new step 0
of the build (`tools/build/base_faces.py`) writes each base face at 2048 units per em, every
coordinate and value times 2.048, which keeps each outline's shape and its size in the em, with
each cubic curve as quadratic curves within one unit of 2048. Against the scaled CFF outlines, the
glyphs' boxes differ by at most 0.83 units of 2048 (one glyph of the Italic; every other glyph by
less than half a unit), and every advance is the same. The conversion also sets each left side
bearing to the outline's left edge: Caladea's `hmtx` holds side bearings up to 2 units of 1000 off
its CFF outlines, which a CFF renderer ignores and a TrueType renderer would follow.

## Characters that Caladea lacks

The target's Cambria maps more characters than Caladea in each face, its Regular, which shares its
collection with Cambria Math, the most. Noto Serif gives the Latin, Cyrillic and Greek that it
has, at one factor per style, the median over the characters that it gives of Cambria's ink height
over Noto Serif's (`tools/borrowed_scale.py`):

| Style | Characters from Noto Serif | Factor | Quartiles |
| --- | ---: | ---: | --- |
| Regular | 1,817 | 0.929 | 0.895 to 0.952 |
| Bold | 1,744 | 0.931 | 0.905 to 0.950 |
| Italic | 1,743 | 0.928 | 0.892 to 0.949 |
| Bold Italic | 1,743 | 0.931 | 0.904 to 0.952 |

The other characters stay unmapped, so that a program takes them from another font. In the
Regular, most of them are mathematical symbols and letters (Noto Sans Math has 2,175 of them).

## Prediction of the check of the first draft against Cambria

Written before the check, from Celeborn CF's check against Calibri and the checks of Caladea
against the same Cambria files in `examples/caladea/`. The check runs twice, against the Regular
and against the other three faces, since they are two versions.

| Item | Predicted result | Rejected when |
| --- | --- | --- |
| `hmtx.advanceWidth` | equal | any shared character's advance differs |
| the line values of `hhea` and `OS/2`, and the other `OS/2` and `post` values that `open_draft.py` takes | equal, but `post.italicAngle` of the italic faces, which keeps Caladea's | another value differs |
| `gasp` | equal | differs |
| `hdmx`, `LTSH`, `VDMX`, `MATH`, `vhea`, `vmtx`, `VORG` | absent | either face has one |
| `kern`, `GPOS.kern` | differs, in under 1 % of the compared pairs | equal, or 1 % or more differ |
| `cmap` | subset: the Regular misses more than 2,000 characters, each other face fewer than 600 | another result or count |
| `glyf` boxes, `GSUB`, `GPOS` | differs | equal |

The level of the whole font is then "widths", as for Arimo CF.
