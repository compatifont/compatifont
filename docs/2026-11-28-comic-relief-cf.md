# Comic Relief CF

The open font in the place of Comic Sans MS, built like Gelasio CF: each glyph an outline of an
open base, at Comic Sans MS's advances, kerning and line values. The watch asked for it on
2026-11-28, from the font plan that the owner approved that day ("ok sounds good do that").

## Name

Comic Relief reserves no font name (its license names none), so the font keeps the base's name with
CF, as Arimo CF and Gelasio CF do: Comic Relief CF, PostScript names `ComicReliefCF-...`.

## Bases

| Part | Base | License | Reserved font names |
| --- | --- | --- | --- |
| Latin, Greek, Cyrillic, digits, punctuation | Comic Relief 1.300 (loudifier/Comic-Relief), Regular and Bold | SIL Open Font License 1.1 | none |
| Superscript and subscript digits, currency signs and other signs that Comic Relief lacks | Noto Sans (notofonts/latin-greek-cyrillic), at one factor per style | SIL Open Font License 1.1 | none |

Comic Relief's maker states that it has Comic Sans MS's advances. Its check against the target's
Comic Sans MS 5.15 (`examples/comic-relief/checks/`), the first step of the plan, pairs its Regular
and Bold with Comic Sans MS's: the advances differ in 12 of the 1,166 places, 6 in each face, by
up to 183 units; `GPOS.kern` differs in all 16 compared pairs; the line values `hhea.ascender`,
`hhea.descender`, `OS/2.sTypoAscender`, `OS/2.sTypoDescender` and `OS/2.usWinDescent` differ; and
the device tables `hdmx`, `LTSH`, `VDMX` and `gasp` differ. The build takes all of these from Comic
Sans MS. Comic Relief has TrueType outlines at 2048 units per em, as Comic Sans MS has.

Comic Sans MS kerns in `GPOS` only, with no `kern` table, so the build takes its `GPOS` pair
lookups, as for Georgia and Segoe UI. Each of its four faces has `hdmx`, `LTSH`, `VDMX` and
`gasp`.

## Italic styles

Comic Sans MS has four faces and Comic Relief two, a Regular and a Bold. By the exception in
`AGENTS.md` for a base without the italic styles of its closed font, the Italic and the Bold Italic
take the Regular's and the Bold's outlines, slanted by one shear for the font and recorded in the
recipe (`slant` and `slanted` in its base), with no other change of shape; step 0 of the build
writes them (`tools/build/base_faces.py --slant`), and `tools/build/outline_check.py --slant`
checks each italic glyph against the upright base's own file.

The angle is 9 degrees, measured on the target's Comic Sans MS (`tools/slant_angle.py`). Its
italic faces keep the upright faces' advances in all 705 characters and their ink heights, and
their ink widths fit the upright glyphs slanted by 9 degrees best of the angles from 0 to 15
degrees by half a degree, and of those from 8.5 to 9.5 by a tenth: the median difference is 1.0
unit in the Italic and 0.9 in the Bold Italic, and 492 and 522 of the 703 glyphs with ink are
within 2 units. At 8.9 and 9.1 degrees the medians are 1.7 and 1.9 in the Italic and 1.7 and 1.8
in the Bold Italic. Comic Sans MS's `post.italicAngle` says 10 degrees, at which the median
difference is 15.5 units in both; the italic faces still take that value from Comic Sans MS with
its other values.

## Characters that Comic Relief lacks

Comic Sans MS maps 705 characters in each face, and Comic Relief 694, of which 111 are characters
that Comic Sans MS lacks (Vietnamese letters and combining marks among them); the build keeps
Comic Sans MS's character coverage, as for the other fonts. Of the 122 characters of each face
that Comic Relief lacks, Noto Sans gives 26: the hyphen U+2010, the one dot leader U+2024, the
superscript and subscript digits and the currency signs U+20B8 to U+20BE, at one factor per style,
the median over those characters of Comic Sans MS's ink height over Noto Sans's
(`tools/borrowed_scale.py`). The italic styles take Noto Sans's own italic faces:

| Style | Noto Sans face | Characters | Factor |
| --- | --- | ---: | ---: |
| Regular | Regular | 26 | 0.984 |
| Bold | Bold | 26 | 0.984 |
| Italic | Italic | 26 | 0.993 |
| Bold Italic | Bold Italic | 26 | 0.989 |

The other 96 characters of each face are Armenian, which no base draws; they stay unmapped, so
that a program draws them with another font, as Sindar CF leaves Segoe UI's Armenian.

## Prediction of the check of the first draft against Comic Sans MS

Written before the build, from the check of Comic Relief against the same Comic Sans MS files and
the checks of Gelasio CF and Sindar CF. The check pairs all four faces.

| Item | Predicted result | Rejected when |
| --- | --- | --- |
| `hmtx.advanceWidth` | equal | any shared character's advance differs |
| the line values of `hhea` and `OS/2`, and the other `OS/2` and `post` values that `open_draft.py` takes | equal | another value differs |
| `gasp`, `hdmx`, `LTSH`, `VDMX` | equal | differs |
| `kern` | absent | either side has one |
| `GPOS.kern` | equal | any compared pair differs |
| `MATH`, `vhea`, `vmtx`, `VORG` | absent | either face has one |
| `cmap` | subset, 384 missing characters, 96 in each face | another result or count |
| `glyf` boxes, `GSUB`, `GPOS` | differ | equal |

The level of the whole font is then "widths". The glyph sheets are looked at for glyphs that the
moves toward Comic Sans MS's ink put in a wrong place, in the italic faces most of all, whose
slanted glyphs are not Comic Sans MS's own italic outlines; the recipe starts with
`places = "closer"`, as Gelasio CF's and Sindar CF's do.
