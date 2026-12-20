# Arimo CF

<p align="center"><img src="cover.svg" alt="Arimo CF" width="880"></p>

Arimo CF is an open font that tracks the layout of Arial. Its outlines are its own, from
Arimo, Mirza and the fonts below, and every value of Arial that a layout reads, such as each glyph's
advance, the line values and the kerning, is Arial's, so that a document set in Arial breaks its lines and
pages in the same places with Arimo CF. Its checks in [`checks/`](checks) name the version of
Arial that it matches.

## Credits

Arimo CF is drawn from:

- Arimo, designed by Steve Matteson and made by Monotype Imaging Inc. (googlefonts/arimo);
- Mirza, for Arabic: Arabic design by Kourosh Beigpour, Latin design by Eduardo Tunni, engineering by Lasse Fister (google/fonts, ofl/mirza);
- Inter, for characters that Arial lacks: designed by Rasmus Andersson, copyright The Inter Project Authors (rsms/inter);
- Noto Sans and Noto Sans Armenian, designed by the Monotype Design Team and made by Monotype Imaging Inc. (notofonts/latin-greek-cyrillic, notofonts/armenian), for the Armenian, the Latin Extended letters, the currency signs and the ligatures that Arimo lacks;
- Noto Sans Hebrew, designed by Ben Nathan and made by Google LLC (notofonts/hebrew), for a Hebrew letter that Arimo lacks;
- Noto Sans Arabic, designed by the Monotype Design Team, Nadine Chahine, Nizar Qandah and Khaled Hosny and made by Monotype Imaging Inc. (notofonts/arabic), for the Arabic signs that Mirza lacks or leaves empty.

[`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in them.

## Use

The four faces are in [`files/`](files): `ArimoCF-Regular.ttf`, `ArimoCF-Bold.ttf`,
`ArimoCF-Italic.ttf` and `ArimoCF-BoldItalic.ttf`. A Rust program compiles them in with the crate
`compatifont-fonts` and its feature `arimo-cf`:

```sh
cargo add compatifont-fonts --features arimo-cf
```

A JavaScript program fetches the released faces from `https://cdn.compatifont.com` with the npm
package [`@compatifont/fonts`](https://www.npmjs.com/package/@compatifont/fonts).
[`BUILD.toml`](BUILD.toml) records the build of the faces in [`files/`](files).

## Build

`python3 -I -B tools/fonts.py build arimo-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check arimo-cf --office DIR` builds it again from that record and fails
unless every byte is equal.

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
