# Intos Display CF

<p align="center"><img src="cover.svg" alt="Intos Display CF" width="880"></p>

Intos Display CF is an open font that tracks the layout of Aptos Display. Its outlines are its
own, from Intos Display and the fonts below, and every value of Aptos Display that a layout reads,
such as each glyph's advance and the line values, is Aptos Display's, so that a document set in
Aptos Display breaks its lines and pages in the same places with Intos Display CF. Kerning is an
exception: the `kern` table gives each pair Aptos Display's value, but the `kern` feature of the
`GPOS` table gives some pairs values other than Aptos Display's, so text that a program kerns can
break its lines in other places. Its checks in [`checks/`](checks) name the version of Aptos
Display that it matches and count the pairs that differ, and its description lists the characters
of Aptos Display that it does not map yet, each with the reason.

Like Aptos Display, it has a Regular, a Bold and an Italic face and no Bold Italic: for bold italic
text, a program slants the Bold face, as it does with Aptos Display.

## Credits

Intos Display CF is drawn from:

- Intos Display, made by the Intos Project Authors (muglug/intos) from Inter, designed by Rasmus
  Andersson (rsms/inter), for every glyph that it draws, with its kerning and mark places;
- Noto Sans, designed by the Monotype Design Team and made by Monotype Imaging Inc.
  (notofonts/latin-greek-cyrillic), for the Greek, Cyrillic, combining marks and signs that Intos
  Display lacks;
- Noto Sans Symbols and Noto Sans Symbols 2, designed by the Monotype Design Team and made by
  Monotype Imaging Inc. (notofonts/symbols), for the circled numbers, the ballot boxes and other
  signs;
- Noto Sans Math, designed by the Monotype Design Team, Delve Withrington and Jeff Kellem and
  made by Monotype Imaging Inc. and Delve Fonts LLC (notofonts/math), for the mathematical signs
  and the box-drawing lines;
- Mirza, with Arabic design by Kourosh Beigpour, Latin design by Eduardo Tunni and engineering by
  Lasse Fister (google/fonts, ofl/mirza), for the two Arabic signs;
- Arimo, designed by Steve Matteson and made by Monotype Imaging Inc. (googlefonts/arimo), for
  the Coptic letters of the Greek block and a box-drawing line;
- Noto Sans Armenian, Noto Sans Bengali, Noto Sans Gujarati, Noto Sans Tamil and Noto Sans
  Khmer, designed by the Monotype Design Team and made by Monotype Imaging Inc.
  (notofonts/armenian, notofonts/bengali, notofonts/gujarati, notofonts/tamil and
  notofonts/khmer), for six currency signs.

Each borrowed font is drawn at one size for each style, so that its signs stand as tall as Aptos
Display's. The five Noto Sans fonts of currency signs have upright faces only; the italics take
their glyphs slanted by Aptos Display's own slant. Intos Display CF uses none of its bases'
reserved font names. [`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in them.

## Use

The three faces are in [`files/`](files): `IntosDisplayCF-Regular.ttf`, `IntosDisplayCF-Bold.ttf`
and `IntosDisplayCF-Italic.ttf`. A Rust program compiles them in with the crate
`compatifont-fonts` and its feature `intos-display-cf`:

```sh
cargo add compatifont-fonts --features intos-display-cf
```

A JavaScript program fetches the released faces from `https://cdn.compatifont.com` with the npm
package [`@compatifont/fonts`](https://www.npmjs.com/package/@compatifont/fonts).
[`BUILD.toml`](BUILD.toml) records the build of the faces in [`files/`](files).

## Build

`python3 -I -B tools/fonts.py build intos-display-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check intos-display-cf --office DIR` builds it again from that
record and fails unless every byte is equal. The design notes are in
[`docs/2026-11-28-intos-display-cf.md`](../../docs/2026-11-28-intos-display-cf.md).

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
