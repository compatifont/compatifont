# Plumeria CF

<p align="center"><img src="cover.svg" alt="Plumeria CF" width="880"></p>

Plumeria CF is an open font that tracks the layout of Leelawadee UI. Its outlines are its own,
from Noto Sans (Latin and Vietnamese), Noto Sans Thai Looped (looped Thai matching Leelawadee
UI's design), Noto Sans Lao Looped (looped Lao), Noto Sans Khmer, and Noto symbol fonts, and every
value of Leelawadee UI that a layout reads, such as each glyph's advance, the kerning and the line
values, is Leelawadee UI's, so that a document set in Leelawadee UI breaks its lines and pages in
the same places with Plumeria CF. Its checks in [`checks/`](checks) name the version of Leelawadee
UI that it matches, and its description lists what it does not map.

Leelawadee UI's Semilight family has no Plumeria CF face yet.

## Credits

Plumeria CF is drawn from:

- Noto Sans, designed by the Monotype Design Team and made by Monotype Imaging Inc.
  (notofonts/latin-greek-cyrillic), for the Latin, Vietnamese, punctuation and currency signs;
- Noto Sans Thai Looped, designed by the Cadson Demak Team and made by Cadson Demak Co., Ltd.
  (notofonts/thai), for the looped Thai;
- Noto Sans Lao Looped, designed by Mark Frömberg and Ben Mitchell and made by The Fontpad Ltd
  (notofonts/lao), for the looped Lao;
- Noto Sans Khmer, designed by Danh Hong and the Monotype Design Team and made by Monotype Imaging
  Inc. (notofonts/khmer), for the Khmer;
- Noto Sans Symbols 2, designed by the Monotype Design Team and made by Monotype Imaging Inc.
  (notofonts/symbols), for the geometric shapes and bullet operator;
- Noto Sans Math, designed by the Monotype Design Team, Delve Withrington and Jeff Kellem and made
  by Monotype Imaging Inc. and Delve Fonts LLC (notofonts/math), for the mathematical signs.

Each borrowed Noto font is drawn at one uniform size per style, so that its letters and signs stand
as tall as Leelawadee UI's, with Thai, Lao, and Khmer fitted across their variable `wdth` and
`wght` axes so each letter matches Leelawadee UI's width at a constant stroke weight. None of the
licenses reserve a font name. [`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in
them.

## Use

The two faces are in [`files/`](files): `PlumeriaCF-Regular.ttf` and `PlumeriaCF-Bold.ttf`.
A Rust program compiles them in with the crate `compatifont-fonts` and its feature
`plumeria-cf`:

```sh
cargo add compatifont-fonts --features plumeria-cf
```

A JavaScript program fetches the released faces from `https://cdn.compatifont.com` with the npm
package [`@compatifont/fonts`](https://www.npmjs.com/package/@compatifont/fonts).
[`BUILD.toml`](BUILD.toml) records the build of the faces in [`files/`](files).

## Build

`python3 -I -B tools/fonts.py build plumeria-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check plumeria-cf --office DIR` builds it again from that record
and fails unless every byte is equal.

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
