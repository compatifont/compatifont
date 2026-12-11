# Sindar CF

<p align="center"><img src="cover.svg" alt="Sindar CF" width="880"></p>

Sindar CF is an open font that tracks the layout of Segoe UI. Its outlines are its own, from
Selawik and the Noto fonts, and every value of Segoe UI that a layout reads, such as each glyph's
advance, the kerning and the line values, is Segoe UI's, so that a document set in Segoe UI breaks
its lines and pages in the same places with Sindar CF. Its checks in [`checks/`](checks) name the
versions of Segoe UI that it matches, and its description lists what it does not map.

Selawik has no italic faces, so the Italic and Bold Italic of Sindar CF are its Regular and Bold
slanted by one angle, the angle that Segoe UI's own italic faces declare, at the advances, kerning
and line values of Segoe UI's italic faces. Segoe UI's italic faces are true italics, with shapes of
their own; Sindar CF's are slanted upright shapes. Segoe UI's Light and Semilight families have no
Sindar CF faces yet.

## Credits

Sindar CF is drawn from:

- Selawik, designed by Aaron Bell and made by Microsoft Corporation (microsoft/Selawik), for the
  Latin;
- Noto Sans, Noto Sans Symbols and Noto Sans Symbols 2, designed by the Monotype Design Team and
  made by Monotype Imaging Inc. (notofonts/latin-greek-cyrillic, notofonts/symbols), for the Latin,
  Greek, Cyrillic and signs that Selawik lacks;
- Noto Sans Math, designed by Delve Withrington and Jeff Kellem (notofonts/math), for the
  mathematical signs that Selawik lacks;
- the Noto fonts made for other scripts: Noto Sans Armenian, Bengali, Coptic, Devanagari,
  Georgian, Gujarati, Gurmukhi, Hebrew, Kannada, Khmer, Lao, Lisu, Malayalam, Mongolian, Myanmar,
  New Tai Lue, NKo, Oriya, Tamil, Telugu, Thai and Vai, and Noto Serif Tibetan, made by Monotype
  Imaging Inc., Google LLC and Universal Thirst ehf. with the designers that
  [`FONTLOG.txt`](FONTLOG.txt) names (notofonts/armenian and the other repositories of
  notofonts named after each script), for the Armenian, Georgian, Hebrew, Lisu and Coptic letters
  and the digits and currency signs of the other scripts;
- Noto Sans Arabic, designed by the Monotype Design Team, Nadine Chahine, Nizar Qandah and
  Khaled Hosny and made by Monotype Imaging Inc. (notofonts/arabic), for the Arabic of the Regular
  and Bold faces.

The Noto fonts are drawn at one size for each style, so that their letters stand as tall as Segoe
UI's. Noto Sans Arabic is the exception: it keeps its own size, as tall as Segoe UI's Arabic, at
Segoe UI's places and advances; Segoe UI's italics have no Arabic letters. The fonts of other
scripts have upright faces only; the italic faces take the Armenian, Georgian, Lisu, Coptic and the
baht sign from them slanted by Sindar CF's one angle, as Segoe UI's italic faces slant their own.
Segoe UI draws the Nuskhuri letters of the Georgian slanted in every face, so every face of Sindar
CF takes Noto's Nuskhuri slanted by one angle of its own. Selawik reserves its name, so Sindar CF
does not use it; the Noto fonts reserve none. [`FONTLOG.txt`](FONTLOG.txt) tells what this
repository changed in them.

## Use

The four faces are in [`files/`](files): `SindarCF-Regular.ttf`, `SindarCF-Bold.ttf`,
`SindarCF-Italic.ttf` and `SindarCF-BoldItalic.ttf`. A Rust program compiles them in with the
crate `compatifont-fonts` and its feature `sindar-cf`:

```sh
cargo add compatifont-fonts --features sindar-cf
```

A JavaScript program fetches the released faces from `https://cdn.compatifont.com` with the npm
package [`@compatifont/fonts`](https://www.npmjs.com/package/@compatifont/fonts).
[`BUILD.toml`](BUILD.toml) records the build of the faces in [`files/`](files).

## Build

`python3 -I -B tools/fonts.py build sindar-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check sindar-cf --office DIR` builds it again from that record and
fails unless every byte is equal. The design notes are in
[`docs/2026-11-28-sindar-cf.md`](../../docs/2026-11-28-sindar-cf.md), for the italic faces
[`docs/2026-11-28-sindar-cf-italics.md`](../../docs/2026-11-28-sindar-cf-italics.md), and for the
Arabic [`docs/2026-11-29-sindar-cf-arabic.md`](../../docs/2026-11-29-sindar-cf-arabic.md).

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
