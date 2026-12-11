# Arimo CF

<p align="center"><img src="cover.svg" alt="Arimo CF" width="880"></p>

Arimo CF is an open font that tracks the layout of Arial. Its outlines are its own, from
Arimo, Mirza and Inter, and every value of Arial that a layout reads, such as each glyph's
advance, the line values and the kerning, is Arial's, so that a document set in Arial breaks its lines and
pages in the same places with Arimo CF. Its checks in [`checks/`](checks) name the version of
Arial that it matches.

## Credits

Arimo CF is drawn from:

- Arimo, designed by Steve Matteson and made by Monotype Imaging Inc. (googlefonts/arimo);
- Mirza, for Arabic: Arabic design by Kourosh Beigpour, Latin design by Eduardo Tunni, engineering by Lasse Fister (google/fonts, ofl/mirza);
- Inter, for characters that Arial lacks: designed by Rasmus Andersson, copyright The Inter Project Authors (rsms/inter).

[`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in them.

## Use

The four faces are in [`files/`](files): `ArimoCF-Regular.ttf`, `ArimoCF-Bold.ttf`,
`ArimoCF-Italic.ttf` and `ArimoCF-BoldItalic.ttf`. A Rust program compiles them in with the crate
`compatifont-fonts` and its feature `arimo-cf`:

```toml
compatifont-fonts = { git = "https://github.com/compatifont/compatifont", rev = "<commit>", features = ["arimo-cf"] }
```

The font is not released yet; each build is a draft, named in [`BUILD.toml`](BUILD.toml).

## Build

`python3 -I -B tools/fonts.py build arimo-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check arimo-cf --office DIR` builds it again from that record and fails
unless every byte is equal.

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
