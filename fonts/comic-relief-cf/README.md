# Comic Relief CF

<p align="center"><img src="cover.svg" alt="Comic Relief CF" width="880"></p>

Comic Relief CF is an open font that tracks the layout of Comic Sans MS. Its outlines are its own,
from Comic Relief, Noto Sans, Arimo and Noto Sans Armenian, and every value of Comic Sans MS that
a layout reads, such as each glyph's advance, the kerning and the line values, is Comic Sans
MS's, so that a document set in Comic Sans MS breaks its lines and pages in the same places with
Comic Relief CF. Its checks in [`checks/`](checks) name the versions of Comic Sans MS that it
matches, and its description lists what it does not map.

Comic Relief has no italic faces, so the Italic and Bold Italic of Comic Relief CF are its Regular
and Bold slanted by one angle, the slant of Comic Sans MS's own italic faces, which keep their
upright faces' advances. Comic Sans MS keeps its box-drawing characters upright in its italic
faces, and so does Comic Relief CF: its italic faces take them from Comic Relief's upright faces.

## Credits

Comic Relief CF is drawn from:

- Comic Relief, designed by Jeff Davis and made by Loudifier (loudifier/Comic-Relief), for the
  Latin, Greek and Cyrillic;
- Noto Sans, designed by the Monotype Design Team and made by Monotype Imaging Inc.
  (notofonts/latin-greek-cyrillic), for the superscript and subscript digits and other signs
  that Comic Relief lacks;
- Arimo, designed by Steve Matteson and made by Monotype Imaging Inc. (googlefonts/arimo), for
  the currency signs U+20B8 to U+20BE;
- Noto Sans Armenian, designed by the Monotype Design Team and made by Monotype Imaging Inc.
  (notofonts/armenian), for the Armenian.

Each of these fonts is drawn at one size for each style, so that its signs and letters stand as
tall as Comic Sans MS's. Noto Sans Armenian has upright faces only; the italic faces take its
letters slanted by Comic Relief CF's one angle. Comic Relief CF uses none of its bases' reserved
font names; they reserve none.
[`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in them.

## Use

The four faces are in [`files/`](files): `ComicReliefCF-Regular.ttf`, `ComicReliefCF-Bold.ttf`,
`ComicReliefCF-Italic.ttf` and `ComicReliefCF-BoldItalic.ttf`. A Rust program compiles them in
with the crate `compatifont-fonts` and its feature `comic-relief-cf`:

```sh
cargo add compatifont-fonts --features comic-relief-cf
```

A JavaScript program fetches the released faces from `https://cdn.compatifont.com` with the npm
package [`@compatifont/fonts`](https://www.npmjs.com/package/@compatifont/fonts).
[`BUILD.toml`](BUILD.toml) records the build of the faces in [`files/`](files).

## Build

`python3 -I -B tools/fonts.py build comic-relief-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check comic-relief-cf --office DIR` builds it again from that record
and fails unless every byte is equal. The design notes are in
[`docs/2026-11-28-comic-relief-cf.md`](../../docs/2026-11-28-comic-relief-cf.md).

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
