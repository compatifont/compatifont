# Celeborn CF

<p align="center"><img src="cover.svg" alt="Celeborn CF" width="880"></p>

Celeborn CF is an open font that tracks the layout of Calibri. Its outlines are its own, from
Carlito and the fonts below, and every value of Calibri that a layout reads, such as each glyph's
advance and the line values, is Calibri's, so that a document set in Calibri breaks its lines and
pages in the same places with Celeborn CF. Kerning is an exception: the `kern` table gives each
pair Calibri's value, but the `kern` feature of the `GPOS` table gives some pairs values other than
Calibri's, so text that a program kerns can break its lines in other places. Its checks in
[`checks/`](checks) name the version of Calibri that it matches and count the pairs that differ,
and its description lists the characters of Calibri that it does not map yet, each with the
reason.

## Credits

Celeborn CF is drawn from:

- Carlito, designed by Lukasz Dziedzic and made by tyPoland Lukasz Dziedzic (google/fonts,
  ofl/carlito), for the Latin, Cyrillic and Greek;
- Lato, designed by Lukasz Dziedzic with Adam Twardoch and Botio Nikoltchev and made by tyPoland
  Lukasz Dziedzic, for the combining marks and the few letters and signs that Carlito lacks;
- Noto Sans, designed by the Monotype Design Team and made by Monotype Imaging Inc.
  (notofonts/latin-greek-cyrillic), for the other Latin, Cyrillic and Greek;
- Arimo, designed by Steve Matteson and made by Monotype Imaging Inc. (googlefonts/arimo), for
  the Hebrew;
- Mirza, with Arabic design by Kourosh Beigpour, Latin design by Eduardo Tunni and engineering by
  Lasse Fister (google/fonts, ofl/mirza), for the Arabic.

Each borrowed font is drawn at one size for each style, so that its letters stand as tall as
Calibri's. The Arabic keeps Mirza's outlines at Calibri's places and advances. Celeborn CF uses
none of its bases' reserved font names. [`FONTLOG.txt`](FONTLOG.txt)
tells what this repository changed in them.

## Use

The four faces are in [`files/`](files): `CelebornCF-Regular.ttf`, `CelebornCF-Bold.ttf`,
`CelebornCF-Italic.ttf` and `CelebornCF-BoldItalic.ttf`. A Rust program compiles them in with the
crate `compatifont-fonts` and its feature `celeborn-cf`:

```sh
cargo add compatifont-fonts --features celeborn-cf
```

A JavaScript program fetches the released faces from `https://cdn.compatifont.com` with the npm
package [`@compatifont/fonts`](https://www.npmjs.com/package/@compatifont/fonts).
[`BUILD.toml`](BUILD.toml) records the build of the faces in [`files/`](files).

## Build

`python3 -I -B tools/fonts.py build celeborn-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check celeborn-cf --office DIR` builds it again from that record and
fails unless every byte is equal. The design notes are in
[`docs/2026-11-27-celeborn-cf.md`](../../docs/2026-11-27-celeborn-cf.md).

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
