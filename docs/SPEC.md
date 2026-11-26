# Compatifont format, version 1

Status: draft. The format changes in place until its first release.

## Terms

- **Proprietary font:** a font whose files may not be shared freely, such as Arial or Calibri.
- **Compatible font:** an open font that can replace a proprietary font in a document, with the
  layout of the text kept to a stated match level.
- **Description:** one TOML file that describes one compatible font family: its files and the
  proprietary fonts that it can replace.
- **Match level:** how closely a compatible font keeps the layout of a proprietary font.
- **Basis:** why a description claims a match level: the maker says so, a known list says so, or
  a check measured it.
- **Check:** a file that records what the checker measured for one compatible font and one
  version of one proprietary font.

## Match levels

| Level | What is equal | What a program can rely on |
|---|---|---|
| `layout` | every value that text layout reads: the advance width of each glyph, kerning, the line metrics (`hhea`, the `OS/2` typo and win values, the line gap), the device tables (`hdmx`, `VDMX`, `LTSH`), and the glyphs and positions that shaping gives | the same lines, pages and glyph positions |
| `widths` | the advance width of every character, in units of the em | the same line breaks where the program does not kern; line heights, kerning and shaping can differ |
| `look` | nothing measurable; the font looks alike | nothing about layout; lines break in other places |

Each level holds for the characters that both fonts map, or only for the scripts that the
description names.

## Description

A description is a TOML file. In this repository, descriptions live in `fonts/`, one file per
family, named after the family in lowercase with hyphens. A description shipped beside its font
files is named `compatifont.toml`.

```toml
format = 1
family = "Liberation Sans"
version = "2.1.5"
license = "OFL-1.1"
source = "https://github.com/liberationfonts/liberation-fonts/releases/tag/2.1.5"

[[files]]
name = "LiberationSans-Regular.ttf"
style = "Regular"
sha256 = "76d04c18ea243f426b7de1f3ad208e927008f961dc5945e5aad352d0dfde8ee8"

[[compatible_with]]
family = "Arial"
match = "widths"
basis = "maker"
reference = "https://github.com/liberationfonts/liberation-fonts"
```

### Top-level keys

| Key | Required | Value |
|---|---|---|
| `format` | yes | `1` |
| `family` | yes | the family name in the font files (name ID 16, else 1) |
| `version` | yes | the version in the font files (name ID 5, without the word "Version") |
| `license` | yes | an SPDX license expression |
| `source` | yes | where the files of this version can be downloaded |
| `files` | yes | one entry for each file |
| `compatible_with` | yes | one entry for each proprietary family that the font can replace |

### `[[files]]`

| Key | Required | Value |
|---|---|---|
| `name` | yes | the file name |
| `style` | yes | the style name in the file (name ID 17, else 2) |
| `sha256` | yes | the SHA-256 of the file, in lowercase hexadecimal |

### `[[compatible_with]]`

| Key | Required | Value |
|---|---|---|
| `family` | yes | the proprietary family |
| `match` | yes | `layout`, `widths` or `look` |
| `version` | for `layout` | the version of the proprietary family for which the level holds; without it, the level holds for every version that the basis covers |
| `scripts` | no | ISO 15924 codes, such as `["Latn", "Cyrl"]`; without it, every character that both fonts map |
| `basis` | yes | `maker`, `list` or `check` |
| `reference` | yes | for `maker` and `list`, the address of the statement or the list; for `check`, the path of the check file in this repository |

## Rules

- A reader refuses an unknown key, an unknown value of `match` or `basis`, and a `format` that it
  does not know.
- `family`, `version`, each `style` and each `sha256` must equal the files. The checker verifies
  them; they are in the description so that a program can choose a font before it has the files.
- A description and a check never contain the outlines or the numbers of a proprietary font. A
  check stores its results as counts, the level that it found, and the SHA-256 and version of both
  fonts.

## How a program chooses a compatible font

This part is a recommendation. When a document asks for a family that the computer lacks:

1. Collect every compatible font with a `compatible_with` entry for that family.
2. Rank them by match level: `layout`, then `widths`, then `look`.
3. Among equal levels, take one whose `version` equals the version of the proprietary family that
   the document was made with, when the program knows it.
4. A user's own choice comes before this ranking.

## Planned

- **Checks:** files in `checks/`, written by the checker.
- **The checker:** a command that compares a compatible font with a proprietary font on the user's
  own computer and writes a check.
- **Exports:** fontconfig aliases and CSS font lists made from the descriptions.
