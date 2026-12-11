# Noto Symbols CF

<p align="center"><img src="cover.svg" alt="Noto Symbols CF, for the symbols of Symbol, Wingdings, Wingdings 2, Wingdings 3 and Webdings" width="880"></p>

Noto Symbols CF is an open font for the symbols of Symbol, Wingdings, Wingdings 2, Wingdings 3 and
Webdings. A document that sets a character in one of those fonts gives a code of the font, and the
symbol maps in [`characters.txt`](characters.txt) give the Unicode character of each code. Noto
Symbols CF draws each of those characters, so a program that maps the code to its character can
draw the symbol without the symbol font. It shares no widths with the symbol fonts, so such a
program lays out the symbol with the symbol font's own width.

## Credits

Noto Symbols CF is drawn from Noto Sans Math, Noto Sans Symbols 2, Noto Sans Symbols and Noto
Sans, in that order: each character takes the glyph of the first of them that draws it.

- Noto Sans Math, designed by the Monotype Design Team, Delve Withrington and Jeff Kellem, and made
  by Monotype Imaging Inc. and Delve Fonts LLC (notofonts/math);
- Noto Sans Symbols 2 and Noto Sans Symbols, designed by the Monotype Design Team and made by
  Monotype Imaging Inc. (notofonts/symbols);
- Noto Sans, designed by the Monotype Design Team and made by Monotype Imaging Inc.
  (notofonts/latin-greek-cyrillic).

[`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in them.

## Use

The face is in [`files/`](files): `NotoSymbolsCF-Regular.ttf`. A Rust program compiles it in with
the crate `compatifont-fonts` and its feature `noto-symbols-cf`:

```toml
compatifont-fonts = { git = "https://github.com/compatifont/compatifont", rev = "<commit>", features = ["noto-symbols-cf"] }
```

The font is not released yet; each build is a draft, named in [`BUILD.toml`](BUILD.toml).

## Build

`python3 -I -B tools/fonts.py build noto-symbols-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), [`characters.txt`](characters.txt) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input. The font reads
no Office face, so DIR may be an empty folder. `python3 -I -B tools/fonts.py check noto-symbols-cf
--office DIR` builds it again from that record and fails unless every byte is equal.
`python3 -I -B tools/symbol_characters.py DINGBATS fonts/noto-symbols-cf/characters.txt` writes the
list of characters again from the table of the npm package `dingbat-to-unicode`.

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
