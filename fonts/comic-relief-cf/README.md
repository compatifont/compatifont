# Comic Relief CF

<p align="center"><img src="cover.svg" alt="Comic Relief CF" width="880"></p>

Comic Relief CF is an open font that tracks the layout of Comic Sans MS. Its outlines are its own,
from Comic Relief and Noto Sans, and every value of Comic Sans MS that a layout reads, such as each
glyph's advance, the kerning and the line values, is Comic Sans MS's, so that a document set in
Comic Sans MS breaks its lines and pages in the same places with Comic Relief CF. Its checks in
[`checks/`](checks) name the versions of Comic Sans MS that it matches, and its description lists
what it does not map.

Comic Relief has no italic faces, so the Italic and Bold Italic of Comic Relief CF are its Regular
and Bold slanted by one angle, the slant of Comic Sans MS's own italic faces, which keep their
upright faces' advances. Comic Sans MS keeps its box-drawing characters upright in its italic
faces; Comic Relief CF slants them with the other glyphs.

## Credits

Comic Relief CF is drawn from:

- Comic Relief, designed by Jeff Davis and made by Loudifier (loudifier/Comic-Relief), for the
  Latin, Greek and Cyrillic;
- Noto Sans, designed by the Monotype Design Team and made by Monotype Imaging Inc.
  (notofonts/latin-greek-cyrillic), for the superscript and subscript digits, currency signs and
  other signs that Comic Relief lacks.

Noto Sans is drawn at one size for each style, so that its signs stand as tall as Comic Sans
MS's. Comic Relief CF uses none of its bases' reserved font names; they reserve none.
[`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in them.

## Use

The four faces are in [`files/`](files): `ComicReliefCF-Regular.ttf`, `ComicReliefCF-Bold.ttf`,
`ComicReliefCF-Italic.ttf` and `ComicReliefCF-BoldItalic.ttf`. A Rust program compiles them in
with the crate `compatifont-fonts` and its feature `comic-relief-cf`:

```toml
compatifont-fonts = { git = "https://github.com/osolmaz/compatifont", rev = "<commit>", features = ["comic-relief-cf"] }
```

The font is not released yet; each build is a draft, named in [`BUILD.toml`](BUILD.toml).

## Build

`python3 -I -B tools/fonts.py build comic-relief-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check comic-relief-cf --office DIR` builds it again from that record
and fails unless every byte is equal. The design notes are in
[`docs/2026-11-28-comic-relief-cf.md`](../../docs/2026-11-28-comic-relief-cf.md).

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
