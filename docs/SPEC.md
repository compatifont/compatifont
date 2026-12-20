# Compatifont format, version 1

Status: draft. The format changes in place until its first release.

Compatifont is a way for a font to declare that it can replace another font, and in which ways:
which of its values and tables give the same result as the other font's.

## Terms

- **Description:** one TOML file about one font family, the described font, and the fonts that it
  can replace.
- **Described font:** the family that a description is about.
- **Matched font:** a family that the described font can replace, named in `[[compatible_with]]`.
- **Item:** one value or table of a font that two fonts can share, named as OpenType names it,
  such as `hhea.ascender` or `GPOS.kern`.
- **Result:** what holds for one item between the described font and the matched font.
- **Level:** a name for a set of items that are all equal. Readers compute it; files never store
  it.
- **Basis:** why a description claims its results: the maker says so, a known list says so, or a
  check measured them.
- **Check:** a file that records what was measured for one described font and one version of one
  matched font.

## Names from other standards

| What | Named as in |
|---|---|
| tables and their fields | the OpenType specification (ISO/IEC 14496-22): `hhea.lineGap`, `OS/2.sTypoAscender` |
| names in a font | OpenType name IDs: family name, subfamily name, full name, PostScript name, version |
| scripts | ISO 15924 codes, as Unicode and CSS use them: `Latn`, `Arab` |
| licenses | SPDX license expressions |
| file and family keys | Fontist formulas and Google Fonts metadata, where they agree: `family_name`, `full_name`, `post_script_name`, `filename`, `weight`, `style`, `spdx_license`, `homepage` |

## Description

A description is a TOML file. A description shipped beside its font files is named
`compatifont.toml`. In this repository, each family has a folder named after the family in
lowercase with hyphens, in `fonts/` for a font that the repository publishes and in `examples/`
for another maker's font, and its description is the folder's `compatifont.toml`.

```toml
format = 1
family_name = "Liberation Sans"
version = "2.1.5"
spdx_license = "OFL-1.1"
homepage = "https://github.com/liberationfonts/liberation-fonts"
fontist_formula = "liberation"

[[fonts]]
filename = "LiberationSans-Regular.ttf"
subfamily_name = "Regular"
full_name = "Liberation Sans"
post_script_name = "LiberationSans"
weight = 400
style = "normal"
sha256 = "76d04c18ea243f426b7de1f3ad208e927008f961dc5945e5aad352d0dfde8ee8"

[[compatible_with]]
family_name = "Arial"
basis = "maker"
reference = "https://github.com/liberationfonts/liberation-fonts"
subfamilies = { Regular = "Regular", Bold = "Bold", Italic = "Italic", "Bold Italic" = "Bold Italic" }

[compatible_with.items]
"hmtx.advanceWidth" = "equal"
```

### Top-level keys

| Key | Required | Value |
|---|---|---|
| `format` | yes | `1` |
| `family_name` | yes | the typographic family name in the font files (name ID 16, else 1) |
| `version` | yes | the version in the font files (name ID 5, without the word "Version" and anything after the number) |
| `fonts` | yes | one entry for each font file of the family |
| `compatible_with` | no | one entry for each claim or check about a matched font; none for a family that stands in for other fonts by a map of their characters rather than by equal values |
| `spdx_license` | no | an SPDX license expression |
| `homepage` | no | where the family is published |
| `fontist_formula` | no | the name of the family's Fontist formula, for programs that install fonts with Fontist |

### `[[fonts]]`

| Key | Required | Value |
|---|---|---|
| `filename` | yes | the file name |
| `subfamily_name` | yes | the typographic subfamily name (name ID 17, else 2) |
| `full_name` | yes | name ID 4 |
| `post_script_name` | yes | name ID 6 |
| `weight` | yes | `OS/2.usWeightClass` |
| `style` | yes | `"italic"` when bit 0 of `OS/2.fsSelection` is set, else `"normal"` |
| `sha256` | yes | the SHA-256 of the file, in lowercase hexadecimal |

### `[[compatible_with]]`

| Key | Required | Value |
|---|---|---|
| `family_name` | yes | the matched font's family as documents name it: its typographic family name (name ID 16, else 1), or its name ID 1 where that differs, such as Arial Narrow, whose typographic family is Arial; `subfamilies` then names the matched faces by name ID 2 |
| `version` | for `check` | the matched font's version for which the results hold; without it, they hold for every version that the basis covers |
| `subfamilies` | yes | which subfamily of the described font replaces which of the matched font; the checker takes the pairs of the first entry for the family that pairs a subfamily of the matched faces, so that faces of two versions each have their own entry |
| `scripts` | no | ISO 15924 codes that limit every result to those scripts' characters |
| `basis` | yes | `maker`, `list` or `check` |
| `reference` | yes | for `maker` and `list`, the address of the statement or the list; for `check`, the path of the check file |
| `items` | yes | the results, one per item; an item that is not listed is unchecked |
| `not_covered` | no | the characters of the matched font that the described font leaves unmapped on purpose: a list of tables, each with `characters` (a script such as `Geor`, a code point such as `U+05EF`, or a range such as `U+10A0-U+10FF`) and `reason` |

A description can have several entries for one matched font: a maker's claim, and a check for each
version that was measured. An entry with basis `check` lists exactly the results of its check
(for the scripts of `scripts`, when given) and the characters not covered that the check left out.

```toml
[[compatible_with.not_covered]]
characters = "Geor"
reason = "no open base draws Georgian in this design yet"
```

## Items

The set of items is closed. Each item is compared for the subfamilies that `subfamilies` pairs.
Lengths are compared in units of the matched font's em, so two fonts with different
`head.unitsPerEm` can still be equal: a described length is equal when it is the matched length
rounded to the described font's units, the nearest value that the described font can hold.

| Group | Items |
|---|---|
| Widths | `hmtx.advanceWidth` |
| Glyph bounds | `glyf.xMin`, `glyf.yMin`, `glyf.xMax`, `glyf.yMax` |
| Small sizes | `hdmx`, `LTSH`, `gasp` |
| Kerning | `kern`, `GPOS.kern` |
| Line | `hhea.ascender`, `hhea.descender`, `hhea.lineGap`, `OS/2.sTypoAscender`, `OS/2.sTypoDescender`, `OS/2.sTypoLineGap`, `OS/2.usWinAscent`, `OS/2.usWinDescent`, `VDMX` |
| Placement | `OS/2.xAvgCharWidth`, `OS/2.sxHeight`, `OS/2.sCapHeight`, `post.underlinePosition`, `post.underlineThickness`, `OS/2.yStrikeoutPosition`, `OS/2.yStrikeoutSize`, `OS/2.ySubscriptXSize`, `OS/2.ySubscriptYSize`, `OS/2.ySubscriptXOffset`, `OS/2.ySubscriptYOffset`, `OS/2.ySuperscriptXSize`, `OS/2.ySuperscriptYSize`, `OS/2.ySuperscriptXOffset`, `OS/2.ySuperscriptYOffset` |
| Style | `OS/2.usWeightClass`, `OS/2.usWidthClass`, `OS/2.fsSelection`, `OS/2.panose`, `OS/2.ulCodePageRange`, `post.italicAngle`, `post.isFixedPitch` |
| Characters | `cmap` |
| Shaping | `GSUB`, `GPOS` |
| Special tables | `MATH`, `vhea`, `vmtx`, `VORG` |

What each item compares:

- **Character items** compare one value for each character that both fonts map: the groups
  Widths, Glyph bounds, Kerning, Characters and Shaping, and `hdmx`, `LTSH`, `vmtx` and `VORG`.
  Their results can differ by script.
- `glyf.*`: the bounds of all points of the glyph's outline, off-curve points too.
- `hdmx`: each character's advance in whole pixels at each size that either font's `hdmx`
  table records; a size that one font records and the other lacks differs. No size is hinted:
  the widths that a hinter gives at other sizes are that hinter's, and a program checks them with
  its own.
- `LTSH`: each glyph's `yPels`, in pixels. `gasp` and `VDMX` compare their records.
- `kern`: the sum of the values of the horizontal format 0 subtables, for each pair of characters
  that either font's table lists.
- `GPOS.kern`: the placements and advances that the pair positioning lookups of the feature `kern`
  give each pair of characters that either font's lookups cover.
- `GSUB` and `GPOS` shape short samples with each font's default features: each character alone
  and three times in a row, each ordered pair of the letters of a script with at most 400 letters,
  each script's first letter with each mark, and each sequence of characters that a ligature
  substitution of either font joins, each glyph of the sequence named by the character that
  shapes to it alone or in a run of three (so that a ligature of joining forms gets its letters).
  In a script with at most 400 letters, each letter that is no mark also takes each mark of the
  script (general category Mn or Me, of the script or naming it in its script extensions) alone,
  in its first, middle and last form, and each ordered pair of them; and each ligature's sequence
  takes each mark of its script after each of its characters and, when it has at most four
  characters, each ordered pair of them after two of its characters. Marks on the parts of a
  ligature and stacks of marks are where fonts that agree on bare letters most often differ. They also shape each character alone in the math script with
  each of the features `ssty` (values 1 and 2), `flac` and `dtls` that either font has. `GSUB`
  compares what a program's layout reads after the substitutions: how many glyphs a sample
  gives, the characters that each glyph covers (its cluster) and each glyph's advance. Which
  glyph it is, the character's own glyph or another one, is no part of it: two fonts can draw
  two forms with one glyph or with two and lay out text the same way. Outlines are no part of
  it either, as the bounds of glyphs are the `glyf` items. Glyph IDs and glyph names never have
  to agree. `GPOS` compares the positions of the glyphs when their counts and clusters agree.
- `MATH`: the 56 constants and `minConnectorOverlap`, and for each character its italics
  correction, its top accent attachment, whether it is an extended shape, its kerning at each
  corner (the correction heights and kern values), and its vertical and horizontal constructions
  (each variant's advance, and the assembly's italics correction and each part's connector
  lengths, full advance and flags).
- `vhea`: its ascender, descender and line gap.
- Fields compare their value: lengths after scaling, numbers and bits exactly.

## Results

| Result | Meaning |
|---|---|
| `"equal"` | the same value or the same shaping result in every place |
| `{ result = "within", tolerance = N }` | differs by at most N units of the matched font's em |
| `"differs"` | differs by more, or one font lacks the item |
| `"absent"` | neither font has the item |
| `{ result = "subset", missing = N }` | for `cmap`: the described font lacks N characters that the matched font maps |
| `{ result = "superset", extra = N }` | for `cmap`: the described font maps N characters more |

## Levels

Readers compute levels from `items`; a description never stores one.

| Level | Every one of these items is `equal` or `absent` |
|---|---|
| `widths` | `hmtx.advanceWidth` |
| `layout` | the groups Widths, Small sizes, Kerning, Line, Placement and Shaping, and `cmap` is `equal` or `superset` |

## Check

A check is a TOML file in the folder `checks/` of the described font's folder, named
`<described family>-<version>--<matched family>-<version>.toml` in lowercase with hyphens. The
checker writes it; nobody edits it by hand. A shortened example, with one of four subfamilies and
one of 48 items:

```toml
format = 1
checker = "compatifont 0.1.0"
tolerance = 0

[described]
family_name = "Carlito"
version = "1.104"
fonts = [{ subfamily_name = "Regular", filename = "Carlito-Regular.ttf", sha256 = "f6418f708baede9789daef5d458c0f53d2a888af9820e8062934e504fedc6595" }]

[matched]
family_name = "Calibri"
version = "6.27"
fonts = [{ subfamily_name = "Regular", filename = "calibri.ttf", sha256 = "57e93ff143572bcc092c1f56202d43ddc07bb119aa104c6d7af163470fb551f6" }]

[subfamilies]
Regular = "Regular"

[items."hmtx.advanceWidth"]
result = "differs"
compared = 8448
differing = 11
largest_difference = 395

[items."hmtx.advanceWidth".scripts]
Latn = "differs"
Grek = "equal"
```

| Key | Value |
|---|---|
| `checker` | the program and version that measured |
| `tolerance` | the largest difference, in units of the matched font's em, that counts as `within` |
| `described`, `matched` | each family's name and version, and each compared file's subfamily, name and SHA-256 |
| `subfamilies` | the pairs of subfamilies that were compared |
| `uncovered` | the characters that the matched font maps and the described font does not, outside the entry's `not_covered`, counted by script (`Zzzz` for a character of no script); the checker prints them as code points and stores only the counts |
| `not_covered` | the `not_covered` of the description's entry with basis `check` for the matched font, which the check left out of `uncovered` |
| `items` | for each item: its result, the number of places compared and differing, the largest difference in units of the matched font's em, and for character items the result for each script |

All faces of one matched family in a check have one version. A family whose faces have two
versions takes two checks.

## Rules

- A reader refuses an unknown key, an unknown item, an unknown result, and a `format` that it does
  not know.
- `family_name`, `version` and each entry of `fonts` must equal the files; `compatifont verify`
  checks them. They are in the description so that a program can choose a font before it has the
  files.
- An entry with basis `check` must list exactly the results of its check; `compatifont validate`
  checks this.
- A font that a repository builds (its folder has a `recipe.toml`) maps every character of each
  matched font of its checks, or lists it under `not_covered` with a reason: a character that a
  font lacks is drawn with another font and moves the line. `compatifont validate` fails when such
  a check counts an `uncovered` character, or has no `uncovered` count.
- A font file that a repository publishes (in the folder `files` of its font's folder) maps no
  visible character to a glyph without ink, unless a glyph substitution of its `GSUB` leads from
  that glyph alone to a glyph with ink: a program draws such a character as nothing, where it would
  draw an unmapped character with another font. A visible character is one outside the general
  categories `Cc`, `Cf`, `Cs`, `Co`, `Cn`, `Zs`, `Zl` and `Zp` that is not a default ignorable code
  point; a glyph has ink when its outline has a contour of more than one point.
  `compatifont validate` fails on such a character.
- A check stores results and counts, with the version and SHA-256 of both fonts. It never stores a
  copy of either font's values, tables or outlines.

## How a program chooses a font

This part is a recommendation. When a document asks for a family that the program cannot use:

1. Collect every `[[compatible_with]]` entry for that family. When a description has an entry with
   basis `check` for the version of the matched font that the document was made with, that entry
   replaces the description's other entries for the family: a measurement comes before a claim.
2. Rank the entries by level, `layout` before `widths` before none, then by the number of `equal`
   items, then an entry for the document's version before one for another version.
3. A user's own choice comes before this ranking.

## Commands

The `compatifont` command, in `crates/compatifont-cli`:

| Command | What it does |
|---|---|
| `compatifont validate [ROOT]` | reads every description and check, checks each entry with basis `check` against its check, and checks that each published font file draws every visible character that it maps |
| `compatifont verify DESCRIPTION FOLDER` | checks the names, version, weight, style and SHA-256 of the description's files in FOLDER |
| `compatifont check DESCRIPTION --family F --described FOLDER --matched FILE… [--tolerance 0] [--out PATH] [--list SCRIPT]` | measures every item, writes the check, and prints the entry to paste into the description; with `--list`, it also lists on the standard error each shaping sample of that script whose `GSUB` or `GPOS` differs |
| `compatifont entry CHECK [--scripts CODE,…]` | prints the level and the entry of a check, for the characters of the scripts of `--scripts` when given, as an entry with `scripts` |
| `compatifont export fontconfig [--level widths] [ROOT]` | writes a fontconfig file with an `<alias binding="same">` for each matched font that an entry reaches the level for |

A file of a collection is named with `#N` after it, such as `cambria.ttc#0`. Exit code 1 means
that files disagree with a description or a check; exit code 2 means unreadable input or wrong
arguments.

CSS has no export: CSS can name a fallback family, but it cannot make one family stand for
another without hiding a family that is installed.
