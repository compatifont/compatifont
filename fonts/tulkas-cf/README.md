# Tulkas CF

<p align="center"><img src="cover.svg" alt="Tulkas CF" width="880"></p>

Tulkas CF is an open font that tracks the layout of Tahoma. Its outlines are DejaVu Sans
Condensed's, with looped Thai from Noto Sans Thai Looped, Hebrew from Noto Sans Hebrew, Arabic
from Noto Sans Arabic, and the remaining letters and signs that DejaVu Sans Condensed lacks from
Noto Sans and the Noto fonts of symbols and scripts. Every value of Tahoma that a layout reads,
such as each glyph's advance, the line values, the kerning and mark positioning, is Tahoma's, so
that a document set in Tahoma breaks its lines and pages in the same places with Tulkas CF. Its
checks in [`checks/`](checks) name the version of Tahoma that it matches.

## Credits

Tulkas CF is drawn from DejaVu Sans Condensed (dejavu-fonts/dejavu-fonts), based on
Bitstream Vera Sans by Bitstream, Inc. with glyphs from Arev by Tavmjong Bah and extensions by the
DejaVu Fonts Team; geometric shapes and bullets from Arimo (googlefonts/arimo); looped Thai from
Noto Sans Thai Looped (notofonts/thai); Hebrew from Noto Sans Hebrew (notofonts/hebrew); Arabic
from Noto Sans Arabic (notofonts/arabic); and remaining letters and signs from Noto Sans
(notofonts/latin-greek-cyrillic), Noto Sans Symbols (notofonts/symbols), Noto Sans Armenian
(notofonts/armenian), Noto Sans Bengali (notofonts/bengali), Noto Sans Gujarati
(notofonts/gujarati), Noto Sans Tamil (notofonts/tamil) and Noto Sans Khmer (notofonts/khmer).
[`FONTLOG.txt`](FONTLOG.txt) lists each font's contributors and what this repository changed in
them.

## Use

The faces are in [`files/`](files): `TulkasCF-Regular.ttf` and
`TulkasCF-Bold.ttf`. A Rust program compiles them in with the crate `compatifont-fonts`
and its feature `tulkas-cf`:

```sh
cargo add compatifont-fonts --features tulkas-cf
```

A JavaScript program fetches the released faces from `https://cdn.compatifont.com` with the npm
package [`@compatifont/fonts`](https://www.npmjs.com/package/@compatifont/fonts).
[`BUILD.toml`](BUILD.toml) records the build of the faces in [`files/`](files).

## Build

`python3 -I -B tools/fonts.py build tulkas-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check tulkas-cf --office DIR` builds it again from that
record and fails unless every byte is equal.

## License

See [`OFL.txt`](OFL.txt) for full copyright notices and license terms.
