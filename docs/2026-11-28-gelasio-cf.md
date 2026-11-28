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
