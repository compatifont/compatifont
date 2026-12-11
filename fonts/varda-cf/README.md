# Varda CF

<p align="center"><img src="cover.svg" alt="Varda CF" width="880"></p>

Varda CF is an open font that tracks the layout of Verdana. Its outlines are DejaVu Sans's, with
geometric shapes and the bullet operator from Arimo and the few currency signs and marks that
DejaVu Sans lacks from Noto Sans and Noto Sans Armenian.
Every value of Verdana that a layout reads, such as each glyph's advance, the line values and the
kerning, is Verdana's, so that a document set in Verdana breaks its lines and pages in the same
places with Varda CF. Its checks in [`checks/`](checks) name the version of Verdana that it
matches.

## Credits

Varda CF is drawn from DejaVu Sans (dejavu-fonts/dejavu-fonts), based on Bitstream Vera Sans by
Bitstream, Inc. with glyphs from Arev by Tavmjong Bah and extensions by the DejaVu Fonts Team; with
geometric shapes and the bullet operator from Arimo (googlefonts/arimo), and additional currency
signs and marks from Noto Sans (notofonts/latin-greek-cyrillic) and Noto Sans
Armenian (notofonts/armenian). [`FONTLOG.txt`](FONTLOG.txt) lists each font's contributors and what
this repository changed in them.

## Use

The faces are in [`files/`](files): `VardaCF-Regular.ttf`, `VardaCF-Bold.ttf`,
`VardaCF-Italic.ttf` and `VardaCF-BoldItalic.ttf`. A Rust program compiles them in with the crate
`compatifont-fonts` and its feature `varda-cf`:

```sh
cargo add compatifont-fonts --features varda-cf
```

A JavaScript program fetches the released faces from `https://cdn.compatifont.com` with the npm
package [`@compatifont/fonts`](https://www.npmjs.com/package/@compatifont/fonts).
[`BUILD.toml`](BUILD.toml) records the build of the faces in [`files/`](files).

## Build

`python3 -I -B tools/fonts.py build varda-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check varda-cf --office DIR` builds it again from that record and fails
unless every byte is equal.

## License

See [`OFL.txt`](OFL.txt) for full copyright notices and license terms.
