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
now gives a style nothing when it has no factor for that style. Upright letters in an italic face
would look wrong, and a program takes the characters from another font.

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
