# Caladea Math CF

<p align="center"><img src="cover.svg" alt="Caladea Math CF" width="880"></p>

Caladea Math CF is an open font that tracks the layout of Cambria Math. Its outlines are its own,
from Caladea, Noto Serif and open math fonts, and every value of Cambria Math that a layout reads,
such as each glyph's advance, the line values and the numbers of its math table, is Cambria
Math's, so that a document set in Cambria Math breaks its lines and pages in the same places with
Caladea Math CF. Kerning is an exception: the `kern` table gives each pair Cambria Math's value,
but the `kern` feature of the `GPOS` table gives some pairs values other than Cambria Math's, so
text that a program kerns can break its lines in other places. Its checks in [`checks/`](checks)
name the version of Cambria Math that it matches and count the pairs that differ, and its
description lists what it does not map.

Its math table holds Cambria Math's numbers: the constants, each glyph's italic correction, top
accent place and math kerns, and the size of each larger or wider form and of each part of a
growing sign. The forms and parts are STIX Two Math's nearest ones, so an equation takes Cambria
Math's places while some signs draw a little larger or smaller than Cambria Math's. The large operators, such as ∑ ∏ ∫, and the non-assembled vertical forms of √ are exactly as tall
as Cambria Math's, each from the open math font whose strokes come nearest Cambria Math's. The
math signs, including ∞, sit on the middles of Cambria Math's signs.

## Credits

Caladea Math CF is drawn from:

- Caladea, designed by Carolina Giovagnoli and Andres Torresi (huertatipografica/Caladea), for the
  Latin;
- Noto Serif, designed by the Monotype Design Team and made by Monotype Imaging Inc.
  (notofonts/latin-greek-cyrillic), for the Latin, Cyrillic and Greek that Caladea lacks;
- STIX Two Math, of the STIX Fonts Project, designed by Ross Mills, John Hudson and Paul Hanslow
  of Tiro Typeworks, with prior portions by MicroPress Inc. and Coen Hoffman, and its sans math
  letters derived from Source Sans, designed by Paul Hunt (stipub/stixfonts), for the math
  letters, operators, arrows and growing signs that Caladea lacks. STIX Fonts and STIX Two are
  trademarks of the Institute of Electrical and Electronics Engineers, Inc.;
- KpMath (Regular, Semibold and Bold), Daniel Flipo's OpenType math version of Christophe
  Caignaert's Kp fonts (CTAN kpfonts-otf), for large operators;
- Garamond-Math, by Yuansheng Zhao and Xiangdong Zeng (CTAN garamond-math), for large operators;
- XCharter Math (Regular and Bold), Daniel Flipo's OpenType math font for XCharter (CTAN
  xcharter-math), for large operators.

Noto Serif and STIX Two Math are each drawn at one size, so that their signs stand as tall as
Cambria Math's; each large operator is drawn at its own size, as tall as Cambria Math's. Caladea
Math CF uses none of its bases' reserved font names.
[`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in them.

## Use

The face is in [`files/`](files): `CaladeaMathCF-Regular.ttf`. A Rust program compiles it in with
the crate `compatifont-fonts` and its feature `caladea-math-cf`:

```sh
cargo add compatifont-fonts --features caladea-math-cf
```

A JavaScript program fetches the released face from `https://cdn.compatifont.com` with the npm
package [`@compatifont/fonts`](https://www.npmjs.com/package/@compatifont/fonts).
[`BUILD.toml`](BUILD.toml) records the build of the face in [`files/`](files).

## Build

`python3 -I -B tools/fonts.py build caladea-math-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check caladea-math-cf --office DIR` builds it again from that record
and fails unless every byte is equal. The design notes are in
[`docs/2026-11-28-caladea-math-cf.md`](../../docs/2026-11-28-caladea-math-cf.md).

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
