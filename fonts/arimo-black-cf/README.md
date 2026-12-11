# Arimo Black CF

<p align="center"><img src="cover.svg" alt="Arimo Black CF" width="880"></p>

Arimo Black CF is an open font that tracks the layout of Arial Black. Its outlines are Arimo's,
extrapolated beyond Bold along its weight axis with one face-wide parameter set so its vertical
stems, horizontal crossbars and cap height match Arial Black, with overlap removal and automatic
counter and ink-area guards. Every value of Arial Black that a layout reads, such as each glyph's
advance, the line values and the kerning, is Arial Black's, so that a document set in Arial Black
breaks its lines and pages in the same places with Arimo Black CF. Its checks in
[`checks/`](checks) name the version of Arial Black that it matches.

## Credits

Arimo Black CF was created by Onur Solmaz, who extrapolated this Black weight from the original
Arimo by Steve Matteson and made kerning and character improvements. It is drawn from Arimo,
designed by Steve Matteson and made by Monotype Imaging Inc. (googlefonts/arimo), with the
arrows of Noto Sans Math, designed by the Monotype Design Team, Delve Withrington and Jeff
Kellem and made by Monotype Imaging Inc. and Delve Fonts LLC (notofonts/math). Neither license
reserves a font name. [`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in them.

Quirks present in Arial Black, such as with `@` and math symbols, have been carried over to
Arimo Black CF on purpose so that documents match Arial Black's layout and appearance.

## Use

The face is in [`files/`](files): `ArimoBlackCF-Regular.ttf`. A Rust program compiles it in with
the crate `compatifont-fonts` and its feature `arimo-black-cf`:

```sh
cargo add compatifont-fonts --features arimo-black-cf
```

A JavaScript program fetches the released face from `https://cdn.compatifont.com` with the npm
package [`@compatifont/fonts`](https://www.npmjs.com/package/@compatifont/fonts).
[`BUILD.toml`](BUILD.toml) records the build of the face in [`files/`](files).

## Build

`python3 -I -B tools/fonts.py build arimo-black-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the base, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check arimo-black-cf --office DIR` builds it again from that record
and fails unless every byte is equal.

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
