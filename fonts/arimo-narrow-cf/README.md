# Arimo Narrow CF

<p align="center"><img src="cover.svg" alt="Arimo Narrow CF" width="880"></p>

Arimo Narrow CF is an open font that tracks the layout of Arial Narrow. Its outlines are Arimo's,
squeezed across by one factor, 0.82, for the whole font, as Arial Narrow is Arial at 0.82 across.
The box-drawing characters, blocks, shapes and other signs that Arial Narrow keeps at Arial's
width keep Arimo's width where Arimo's glyph then covers Arial Narrow's better, and the arrows
are Noto Sans Math's. Every value of Arial Narrow that a layout reads, such as each glyph's
advance, the line values and the kerning, is Arial Narrow's, so that a document set in Arial
Narrow breaks its lines and pages in the same places with Arimo Narrow CF. Its checks in
[`checks/`](checks) name the version of Arial Narrow that it matches.

## Credits

Arimo Narrow CF is drawn from Arimo, designed by Steve Matteson and made by Monotype Imaging Inc.
(googlefonts/arimo), with the arrows of Noto Sans Math, designed by the Monotype Design Team,
Delve Withrington and Jeff Kellem and made by Monotype Imaging Inc. and Delve Fonts LLC
(notofonts/math). Neither license reserves a font name. [`FONTLOG.txt`](FONTLOG.txt) tells what
this repository changed in them.

## Use

The four faces are in [`files/`](files): `ArimoNarrowCF-Regular.ttf`, `ArimoNarrowCF-Bold.ttf`,
`ArimoNarrowCF-Italic.ttf` and `ArimoNarrowCF-BoldItalic.ttf`. A Rust program compiles them in
with the crate `compatifont-fonts` and its feature `arimo-narrow-cf`:

```sh
cargo add compatifont-fonts --features arimo-narrow-cf
```

A JavaScript program fetches the released faces from `https://cdn.compatifont.com` with the npm
package [`@compatifont/fonts`](https://www.npmjs.com/package/@compatifont/fonts).
[`BUILD.toml`](BUILD.toml) records the build of the faces in [`files/`](files).

## Build

`python3 -I -B tools/fonts.py build arimo-narrow-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the base, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check arimo-narrow-cf --office DIR` builds it again from that record
and fails unless every byte is equal. The design notes are in
[`docs/2026-11-28-arimo-narrow-cf.md`](../../docs/2026-11-28-arimo-narrow-cf.md).

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
