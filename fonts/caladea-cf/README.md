# Caladea CF

<p align="center"><img src="cover.svg" alt="Caladea CF" width="880"></p>

Caladea CF is an open font that tracks the layout of Cambria. Its outlines are its own, from
Caladea and Noto Serif, and every value of Cambria that a layout reads, such as each glyph's
advance, the line values and the kerning, is Cambria's, so that a document set in Cambria breaks
its lines and pages in the same places with Caladea CF. Its checks in [`checks/`](checks) name the
versions of Cambria that it matches, and its description lists what it does not map.

## Credits

Caladea CF is drawn from:

- Caladea, designed by Carolina Giovagnoli and Andres Torresi (huertatipografica/Caladea), for the
  Latin;
- Noto Serif, designed by the Monotype Design Team and made by Monotype Imaging Inc.
  (notofonts/latin-greek-cyrillic), for the Latin, Cyrillic and Greek that Caladea lacks.

Noto Serif is drawn at one size for each style, so that its letters stand as tall as Cambria's.
Caladea CF uses none of its bases' reserved font names; they reserve none.
[`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in them.

## Use

The four faces are in [`files/`](files): `CaladeaCF-Regular.ttf`, `CaladeaCF-Bold.ttf`,
`CaladeaCF-Italic.ttf` and `CaladeaCF-BoldItalic.ttf`. A Rust program compiles them in with the
crate `compatifont-fonts` and its feature `caladea-cf`:

```toml
compatifont-fonts = { git = "https://github.com/osolmaz/compatifont", rev = "<commit>", features = ["caladea-cf"] }
```

The font is not released yet; each build is a draft, named in [`BUILD.toml`](BUILD.toml).

## Build

`python3 -I -B tools/fonts.py build caladea-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check caladea-cf --office DIR` builds it again from that record and
fails unless every byte is equal. The design notes are in
[`docs/2026-11-28-caladea-cf.md`](../../docs/2026-11-28-caladea-cf.md).

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
