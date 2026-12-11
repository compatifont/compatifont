# Curunír CF

<p align="center"><img src="cover.svg" alt="Curunír CF" width="880"></p>

Curunír CF is an open font that tracks the layout of Courier New. Its outlines are its own, from
Cousine, Noto Sans Mono and Mirza, and every value of Courier New that a layout reads, such as each
glyph's advance and the line values, is Courier New's, so that a document set in Courier New breaks
its lines and pages in the same places with Curunír CF. Its checks in [`checks/`](checks) name the
versions of Courier New that it matches, and its description lists what it does not map.

## Credits

Curunír CF is drawn from:

- Cousine, designed by Steve Matteson and made by Monotype Imaging Inc. (googlefonts/cousine), for
  the Latin, Greek, Cyrillic and Hebrew;
- Noto Sans Mono, designed by the Monotype Design Team and made by Monotype Imaging Inc.
  (notofonts/latin-greek-cyrillic), for the Latin, Cyrillic and Greek that Cousine lacks;
- Noto Sans Armenian and Noto Sans, designed by the Monotype Design Team and made by Monotype
  Imaging Inc. (notofonts/armenian and notofonts/latin-greek-cyrillic), for the Armenian and five
  Latin ligatures;
- Gelasio, designed by Eben Sorkin (SorkinType/Gelasio), for the baht sign;
- Mirza, with Arabic design by Kourosh Beigpour, Latin design by Eduardo Tunni and engineering by
  Lasse Fister (google/fonts, ofl/mirza), for the Arabic of the Regular and Bold faces.

Each borrowed font is drawn at one size for each style, so that its letters stand as tall as Courier
New's. Noto Sans Mono and Noto Sans Armenian have upright faces only; the italics take their glyphs
slanted by Courier New's own slant. The Arabic keeps Mirza's outlines at Courier New's places and
advances; Courier New's italics have no Arabic. Curunír CF uses none of its bases' reserved font
names; they reserve none. [`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in them.

## Use

The four faces are in [`files/`](files): `CurunirCF-Regular.ttf`, `CurunirCF-Bold.ttf`,
`CurunirCF-Italic.ttf` and `CurunirCF-BoldItalic.ttf`; file names and PostScript names spell the
family without its accent. A Rust program compiles them in with the crate `compatifont-fonts` and
its feature `curunir-cf`:

```sh
cargo add compatifont-fonts --features curunir-cf
```

A JavaScript program fetches the released faces from `https://cdn.compatifont.com` with the npm
package [`@compatifont/fonts`](https://www.npmjs.com/package/@compatifont/fonts).
[`BUILD.toml`](BUILD.toml) records the build of the faces in [`files/`](files).

## Build

`python3 -I -B tools/fonts.py build curunir-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check curunir-cf --office DIR` builds it again from that record and
fails unless every byte is equal. The design notes are in
[`docs/2026-11-28-curunir-cf.md`](../../docs/2026-11-28-curunir-cf.md).

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
