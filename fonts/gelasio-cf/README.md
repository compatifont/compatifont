# Gelasio CF

<p align="center"><img src="cover.svg" alt="Gelasio CF" width="880"></p>

Gelasio CF is an open font that tracks the layout of Georgia. Its outlines are its own, from
Gelasio and Noto Serif, and every value of Georgia that a layout reads, such as each glyph's
advance, the kerning and the line values, is Georgia's, so that a document set in Georgia breaks
its lines and pages in the same places with Gelasio CF. Its checks in [`checks/`](checks) name the
versions of Georgia that it matches, and its description lists what it does not map.

## Credits

Gelasio CF is drawn from:

- Gelasio, designed by Eben Sorkin (SorkinType/Gelasio), for the Latin;
- Noto Serif, designed by the Monotype Design Team and made by Monotype Imaging Inc.
  (notofonts/latin-greek-cyrillic), for the Cyrillic, Greek and further Latin that Gelasio lacks;
- Tinos, designed by Steve Matteson and made by Monotype Imaging Inc. (googlefonts/tinos), for the
  box-drawing lines, shapes and signs that neither of them draws.

Noto Serif and Tinos are each drawn at one size for each style, so that their glyphs stand as
tall as Georgia's.
Gelasio CF uses none of its bases' reserved font names; they reserve none.
[`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in them.

## Use

The four faces are in [`files/`](files): `GelasioCF-Regular.ttf`, `GelasioCF-Bold.ttf`,
`GelasioCF-Italic.ttf` and `GelasioCF-BoldItalic.ttf`. A Rust program compiles them in with the
crate `compatifont-fonts` and its feature `gelasio-cf`:

```sh
cargo add compatifont-fonts --features gelasio-cf
```

A JavaScript program fetches the released faces from `https://cdn.compatifont.com` with the npm
package [`@compatifont/fonts`](https://www.npmjs.com/package/@compatifont/fonts).
[`BUILD.toml`](BUILD.toml) records the build of the faces in [`files/`](files).

## Build

`python3 -I -B tools/fonts.py build gelasio-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check gelasio-cf --office DIR` builds it again from that record and
fails unless every byte is equal. The design notes are in
[`docs/2026-11-28-gelasio-cf.md`](../../docs/2026-11-28-gelasio-cf.md).

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
