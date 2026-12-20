# Tinos CF

<p align="center"><img src="cover.svg" alt="Tinos CF" width="880"></p>

Tinos CF is an open font that tracks the layout of Times New Roman. Its outlines are its own, from
Tinos, Mirza and the fonts below, and every value of Times New Roman that a layout reads, such as each glyph's advance, the
line values and the kerning, is Times New Roman's, so that a document set in Times New Roman breaks its lines and
pages in the same places with Tinos CF. Its checks in [`checks/`](checks) name the version of
Times New Roman that it matches.

## Credits

Tinos CF is drawn from:

- Tinos, designed by Steve Matteson and made by Monotype Imaging Inc. (googlefonts/tinos);
- Mirza, for Arabic: Arabic design by Kourosh Beigpour, Latin design by Eduardo Tunni, engineering by Lasse Fister (google/fonts, ofl/mirza);
- Noto Serif and Noto Serif Armenian, designed by the Monotype Design Team and made by Monotype Imaging Inc. (notofonts/latin-greek-cyrillic, notofonts/armenian), for the Armenian, the Latin Extended letters, the currency signs and the fractions that Tinos lacks;
- DejaVu Sans (dejavu-fonts/dejavu-fonts), based on Bitstream Vera Sans by Bitstream, Inc. with glyphs from Arev by Tavmjong Bah and extensions by the DejaVu Fonts Team, and Noto Sans Symbols, designed by the Monotype Design Team and made by Monotype Imaging Inc. (notofonts/symbols), for the old Roman numerals and the other number forms that Tinos lacks;
- Noto Sans Arabic, designed by the Monotype Design Team, Nadine Chahine, Nizar Qandah and Khaled Hosny and made by Monotype Imaging Inc. (notofonts/arabic), for the Arabic signs that Mirza lacks or leaves empty.

[`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in them.

## Use

The four faces are in [`files/`](files): `TinosCF-Regular.ttf`, `TinosCF-Bold.ttf`,
`TinosCF-Italic.ttf` and `TinosCF-BoldItalic.ttf`. A Rust program compiles them in with the crate
`compatifont-fonts` and its feature `tinos-cf`:

```sh
cargo add compatifont-fonts --features tinos-cf
```

A JavaScript program fetches the released faces from `https://cdn.compatifont.com` with the npm
package [`@compatifont/fonts`](https://www.npmjs.com/package/@compatifont/fonts).
[`BUILD.toml`](BUILD.toml) records the build of the faces in [`files/`](files).

## Build

`python3 -I -B tools/fonts.py build tinos-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check tinos-cf --office DIR` builds it again from that record and fails
unless every byte is equal.

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
