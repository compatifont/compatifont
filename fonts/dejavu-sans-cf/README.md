# DejaVu Sans CF

<p align="center"><img src="cover.svg" alt="DejaVu Sans CF" width="880"></p>

DejaVu Sans CF is an open font that tracks the layout of Verdana. Its outlines are DejaVu Sans's,
with the few currency signs and marks that DejaVu Sans lacks from Noto Sans and Noto Sans Armenian.
Every value of Verdana that a layout reads, such as each glyph's advance, the line values and the
kerning, is Verdana's, so that a document set in Verdana breaks its lines and pages in the same
places with DejaVu Sans CF. Its checks in [`checks/`](checks) name the version of Verdana that it
matches.

## Credits

DejaVu Sans CF is drawn from DejaVu Sans (dejavu-fonts/dejavu-fonts), based on Bitstream Vera Sans
by Bitstream, Inc. with glyphs from Arev by Tavmjong Bah and extensions by the DejaVu Fonts Team;
with additional currency signs and marks from Noto Sans (notofonts/latin-greek-cyrillic) and Noto
Sans Armenian (notofonts/armenian). [`FONTLOG.txt`](FONTLOG.txt) lists each font's contributors and
what this repository changed in them.

## Use

The faces are in [`files/`](files): `DejaVuSansCF-Regular.ttf`, `DejaVuSansCF-Bold.ttf`,
`DejaVuSansCF-Italic.ttf` and `DejaVuSansCF-BoldItalic.ttf`. A Rust program compiles them in with
the crate `compatifont-fonts` and its feature `dejavu-sans-cf`:

```toml
compatifont-fonts = { git = "https://github.com/osolmaz/compatifont", rev = "<commit>", features = ["dejavu-sans-cf"] }
```

The font is not released yet; each build is a draft, named in [`BUILD.toml`](BUILD.toml).

## Build

`python3 -I -B tools/fonts.py build dejavu-sans-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check dejavu-sans-cf --office DIR` builds it again from that record
and fails unless every byte is equal.

## License

See [`OFL.txt`](OFL.txt) for full copyright notices and license terms.
