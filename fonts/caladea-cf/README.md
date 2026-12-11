# Caladea CF

<p align="center"><img src="cover.svg" alt="Caladea CF" width="880"></p>

Caladea CF is an open font that tracks the layout of Cambria. Its outlines are its own, from
Caladea and the open fonts below, and every value of Cambria that a layout reads, such as each
glyph's advance and the line values, is Cambria's, so that a document set in Cambria breaks its
lines and pages in the same places with Caladea CF. Kerning is an exception: the `kern` table gives
each pair Cambria's value, but the `kern` feature of the `GPOS` table gives some pairs values other
than Cambria's, so text that a program kerns can break its lines in other places. Its checks in
[`checks/`](checks) name the versions of Cambria that it matches and count the pairs that differ,
and its description lists what it does not map.

## Credits

Caladea CF is drawn from:

- Caladea, designed by Carolina Giovagnoli and Andres Torresi (huertatipografica/Caladea), for the
  Latin;
- Noto Serif, designed by the Monotype Design Team and made by Monotype Imaging Inc.
  (notofonts/latin-greek-cyrillic), for the Latin, Cyrillic and Greek that Caladea lacks;
- Tinos, designed by Steve Matteson and made by Monotype Imaging Inc. (googlefonts/tinos), for
  the Coptic, box-drawing lines and shapes;
- STIX Two Math, of the STIX Fonts Project, designed by Ross Mills, John Hudson and Paul Hanslow
  of Tiro Typeworks, with prior portions by MicroPress Inc. and Coen Hoffman, and its sans math
  letters derived from Source Sans, designed by Paul Hunt (stipub/stixfonts), for the math
  letters, operators, arrows and other signs, and the circled numbers. STIX Fonts and STIX Two are
  trademarks of the Institute of Electrical and Electronics Engineers, Inc.;
- Noto Serif Armenian, designed by the Monotype Design Team and made by Monotype Imaging Inc.
  (notofonts/armenian), for the Armenian;
- Noto Sans Math, designed by the Monotype Design Team, Delve Withrington and Jeff Kellem, and
  made by Monotype Imaging Inc. and Delve Fonts LLC (notofonts/math), and Noto Sans Symbols 2,
  designed by the Monotype Design Team and made by Monotype Imaging Inc. (notofonts/symbols), for
  the signs that STIX Two Math lacks;
- Gelasio, designed by Eben Sorkin (SorkinType/Gelasio), and Noto Sans Mono, designed by the
  Monotype Design Team and made by Monotype Imaging Inc. (notofonts/latin-greek-cyrillic), for a
  currency sign, a block element and a letter that no font above draws.

Each character takes the glyph of the first of these fonts that draws it. Each is drawn at one
size for each style, so that its glyphs stand as tall as Cambria's. Noto Serif Armenian and Noto
Sans Mono have upright faces only; the italics take their glyphs slanted by Cambria's own slant,
as Cambria slants its Armenian. Caladea CF uses none of its bases' reserved font names.
[`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in them.

## Use

The four faces are in [`files/`](files): `CaladeaCF-Regular.ttf`, `CaladeaCF-Bold.ttf`,
`CaladeaCF-Italic.ttf` and `CaladeaCF-BoldItalic.ttf`. A Rust program compiles them in with the
crate `compatifont-fonts` and its feature `caladea-cf`:

```sh
cargo add compatifont-fonts --features caladea-cf
```

A JavaScript program fetches the released faces from `https://cdn.compatifont.com` with the npm
package [`@compatifont/fonts`](https://www.npmjs.com/package/@compatifont/fonts).
[`BUILD.toml`](BUILD.toml) records the build of the faces in [`files/`](files).

## Build

`python3 -I -B tools/fonts.py build caladea-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check caladea-cf --office DIR` builds it again from that record and
fails unless every byte is equal. The design notes are in
[`docs/2026-11-28-caladea-cf.md`](../../docs/2026-11-28-caladea-cf.md).

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
