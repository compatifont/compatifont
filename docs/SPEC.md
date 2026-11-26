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
- **Basis:** why a description claims its results: the maker says so, a known list says so, or a
  check measured them.
- **Check:** a file that records what was measured for one described font and one version of one
  matched font.

## Names from other standards

| What | Named as in |
|---|---|
| tables and their fields | the OpenType specification (ISO/IEC 14496-22): `hhea.lineGap`, `OS/2.sTypoAscender` |
| OpenType features | OpenType feature tags: `kern`, `mark`, `liga`, `init` |
| names in a font | OpenType name IDs: family name, subfamily name, full name, PostScript name, version |
| scripts | ISO 15924 codes, as Unicode and CSS use them: `Latn`, `Arab` |
| licenses | SPDX license expressions |
| file and family keys | Fontist formulas and Google Fonts metadata, where they agree: `family_name`, `full_name`, `post_script_name`, `filename`, `spdx_license`, `homepage` |

## Description

A description is a TOML file. A description shipped beside its font files is named
`compatifont.toml`. In this repository, descriptions live in `fonts/`, one file per family, named
after the family in lowercase with hyphens.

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
| `version` | yes | the version in the font files (name ID 5, without the word "Version") |
| `fonts` | yes | one entry for each font file of the family |
| `compatible_with` | yes | one entry for each matched font |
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
| `sha256` | yes | the SHA-256 of the file, in lowercase hexadecimal |

### `[[compatible_with]]`

| Key | Required | Value |
|---|---|---|
| `family_name` | yes | the matched font's family |
| `version` | no | the matched font's version for which the results hold; without it, they hold for every version that the basis covers |
| `subfamilies` | yes | which subfamily of the described font replaces which of the matched font |
| `scripts` | no | ISO 15924 codes that limit every result to those scripts' characters |
| `basis` | yes | `maker`, `list` or `check` |
| `reference` | yes | for `maker` and `list`, the address of the statement or the list; for `check`, the path of the check file |
| `items` | yes | the results, one per item; an item that is not listed is unchecked |

## Items

Each item is compared for the subfamilies that `subfamilies` pairs, and for the characters that
both fonts map (or the characters of `scripts`). Lengths are compared in units of the em, so two
fonts with different `head.unitsPerEm` can still be equal.

| Group | Items |
|---|---|
| Widths | `hmtx.advanceWidth` |
| Widths at small sizes | `hdmx`, `LTSH`, `gasp`, and the hinting that changes advances (`fpgm`, `prep`, `glyf` instructions) |
| Kerning | `kern`, `GPOS.kern` |
| Line | `hhea.ascender`, `hhea.descender`, `hhea.lineGap`, `OS/2.sTypoAscender`, `OS/2.sTypoDescender`, `OS/2.sTypoLineGap`, `OS/2.usWinAscent`, `OS/2.usWinDescent`, `VDMX` |
| Placement | `OS/2.sxHeight`, `OS/2.sCapHeight`, `post.underlinePosition`, `post.underlineThickness`, `OS/2.yStrikeoutPosition`, `OS/2.yStrikeoutSize`, `OS/2.ySubscriptXSize`, `OS/2.ySubscriptYSize`, `OS/2.ySubscriptXOffset`, `OS/2.ySubscriptYOffset`, `OS/2.ySuperscriptXSize`, `OS/2.ySuperscriptYSize`, `OS/2.ySuperscriptXOffset`, `OS/2.ySuperscriptYOffset` |
| Style | `OS/2.usWeightClass`, `OS/2.usWidthClass`, `post.italicAngle`, `post.isFixedPitch` |
| Characters | `cmap` |
| Shaping | `GSUB`, and one item per feature, such as `GSUB.liga` or `GSUB.init`; `GPOS.mark`, `GPOS.mkmk` |
| Special tables | `MATH`, `vhea`, `vmtx`, `VORG` |

`GSUB` and its features compare the glyph sequence that shaping gives, as character results;
glyph IDs and glyph names never have to agree. `GPOS` features compare the positions that
shaping gives.

## Results

| Result | Meaning |
|---|---|
| `"equal"` | the same value or the same shaping result |
| `{ result = "within", tolerance = N }` | differs by at most N units of the matched font's em |
| `"differs"` | differs by more |
| `"absent"` | neither font has the item |
| `{ result = "subset", missing = N }` | for `cmap`: the described font lacks N characters that the matched font maps |
| `{ result = "superset", extra = N }` | for `cmap`: the described font maps N characters more |

Any result can also carry `scripts = [...]`, which limits that one result to those scripts.

## Levels

A level is a name for a set of equal items. Readers compute levels from `items`; a description
never stores one.

| Level | Every one of these items is `equal` or `absent` |
|---|---|
| `widths` | `hmtx.advanceWidth` |
| `layout` | the groups Widths, Widths at small sizes, Kerning, Line, Placement and Shaping, and `cmap` is `equal` or `superset` |

## Rules

- A reader refuses an unknown key, an unknown item, an unknown result, and a `format` that it does
  not know.
- `family_name`, `version` and each entry of `fonts` must equal the files. A check verifies them;
  they are in the description so that a program can choose a font before it has the files.
- A check stores results and counts, with the version and SHA-256 of both fonts. It never stores a
  copy of either font's values, tables or outlines.

## How a program chooses a font

This part is a recommendation. When a document asks for a family that the program cannot use:

1. Collect every described font with a `[[compatible_with]]` entry for that family.
2. Rank them by level, `layout` before `widths`, then by the number of `equal` items.
3. Among equal ranks, take one whose `version` equals the version of the matched font that the
   document was made with, when the program knows it.
4. A user's own choice comes before this ranking.

## Planned

- **Checks:** files in `checks/`, in their own format, written by the checker.
- **The checker:** a command that compares two fonts item by item and writes a check.
- **Exports:** fontconfig aliases and CSS font lists made from the descriptions.
