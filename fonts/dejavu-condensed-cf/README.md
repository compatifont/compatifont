# DejaVu Condensed CF

<p align="center"><img src="cover.svg" alt="DejaVu Condensed CF" width="880"></p>

DejaVu Condensed CF is an open font that tracks the layout of Tahoma. Its outlines are DejaVu Sans
Condensed's, with looped Thai from Noto Sans Thai Looped, Hebrew from Noto Sans Hebrew, Arabic
from Noto Sans Arabic, and the remaining letters and signs that DejaVu Sans Condensed lacks from
Noto Sans and the Noto fonts of symbols and scripts. Every value of Tahoma that a layout reads,
such as each glyph's advance, the line values, the kerning and mark positioning, is Tahoma's, so
that a document set in Tahoma breaks its lines and pages in the same places with DejaVu Condensed
CF. Its checks in [`checks/`](checks) name the version of Tahoma that it matches.

## Credits

DejaVu Condensed CF is drawn from DejaVu Sans Condensed (dejavu-fonts/dejavu-fonts), based on
Bitstream Vera Sans by Bitstream, Inc. with glyphs from Arev by Tavmjong Bah and extensions by the
DejaVu Fonts Team; looped Thai from Noto Sans Thai Looped (notofonts/thai); Hebrew from Noto Sans
Hebrew (notofonts/hebrew); Arabic from Noto Sans Arabic (notofonts/arabic); and remaining letters
and signs from Noto Sans (notofonts/latin-greek-cyrillic), Noto Sans Symbols (notofonts/symbols),
Noto Sans Armenian (notofonts/armenian), Noto Sans Bengali (notofonts/bengali), Noto Sans Gujarati
(notofonts/gujarati), Noto Sans Tamil (notofonts/tamil) and Noto Sans Khmer (notofonts/khmer).
[`FONTLOG.txt`](FONTLOG.txt) lists each font's contributors and what this repository changed in
them.

## Use

The faces are in [`files/`](files): `DejaVuCondensedCF-Regular.ttf` and
`DejaVuCondensedCF-Bold.ttf`. A Rust program compiles them in with the crate `compatifont-fonts`
and its feature `dejavu-condensed-cf`:

```toml
compatifont-fonts = { git = "https://github.com/osolmaz/compatifont", rev = "<commit>", features = ["dejavu-condensed-cf"] }
```

The font is not released yet; each build is a draft, named in [`BUILD.toml`](BUILD.toml).

## Build

`python3 -I -B tools/fonts.py build dejavu-condensed-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check dejavu-condensed-cf --office DIR` builds it again from that
record and fails unless every byte is equal.

## License

See [`OFL.txt`](OFL.txt) for full copyright notices and license terms.
