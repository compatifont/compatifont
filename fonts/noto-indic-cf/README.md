# Noto Indic CF

<p align="center"><img src="cover.svg" alt="Noto Indic CF" width="880"></p>

Noto Indic CF is an open font that tracks the layout of Nirmala UI. Its outlines are its own, from
Noto Sans and the Noto fonts for Devanagari, Bengali, Gujarati, Gurmukhi, Kannada, Malayalam, Oriya,
Tamil, Telugu, Sinhala, Chakma, Meetei Mayek, Ol Chiki, Sora Sompeng, and signs, and every value of
Nirmala UI that a layout reads, such as each glyph's advance, the kerning and the line values, is
Nirmala UI's, so that a document set in Nirmala UI breaks its lines and pages in the same places
with Noto Indic CF. Its checks in [`checks/`](checks) name the version of Nirmala UI that it
matches, and its description lists what it does not map.

Nirmala UI's Semilight family and Nirmala Text have no Noto Indic CF faces yet.

## Credits

Noto Indic CF is drawn from:

- Noto Sans, designed by the Monotype Design Team and made by Monotype Imaging Inc.
  (notofonts/latin-greek-cyrillic), for Latin and punctuation;
- Noto Sans Devanagari, designed by Jelle Bosma and the Monotype Design Team and made by Monotype
  Imaging Inc. (notofonts/devanagari), for Devanagari;
- Noto Sans Bengali, designed by Joana Ranito (Universal Thirst) and Jelle Bosma (Monotype Design
  Team) and made by Universal Thirst ehf. (notofonts/bengali), for Bengali;
- Noto Sans Gujarati, designed by Jelle Bosma, the Monotype Design Team and Universal Thirst and
  made by Monotype Imaging Inc. (notofonts/gujarati), for Gujarati;
- Noto Sans Gurmukhi, designed by Jelle Bosma and the Monotype Design Team and made by Monotype
  Imaging Inc. (notofonts/gurmukhi), for Gurmukhi;
- Noto Sans Kannada, designed by Jelle Bosma and the Monotype Design Team and made by Monotype
  Imaging Inc. (notofonts/kannada), for Kannada;
- Noto Sans Malayalam, designed by Jelle Bosma and the Monotype Design Team and made by Monotype
  Imaging Inc. (notofonts/malayalam), for Malayalam;
- Noto Sans Oriya, designed by Amélie Bonet and Sol Matas and made by Google LLC (notofonts/oriya),
  for Oriya;
- Noto Sans Tamil, designed by Jelle Bosma and the Monotype Design Team and made by Monotype
  Imaging Inc. (notofonts/tamil), for Tamil;
- Noto Sans Telugu, designed by Jelle Bosma and the Monotype Design Team and made by Monotype
  Imaging Inc. (notofonts/telugu), for Telugu;
- Noto Sans Sinhala, designed by Pathum Egodawatta, Rajitha Manamperi and Kosala Senevirthane and
  made by Mooniak (notofonts/sinhala), for Sinhala;
- Noto Sans Chakma, designed by Zachary Quinn Scheuren and the Monotype Design Team and made by
  Monotype Imaging Inc. (notofonts/chakma), for Chakma;
- Noto Sans Meetei Mayek, designed by the Monotype Design Team and Neelakash Kshetrimayum and made
  by Monotype Imaging Inc. (notofonts/meetei-mayek), for Meetei Mayek;
- Noto Sans Ol Chiki, designed by the Monotype Design Team and Lewis McGuffie and made by Monotype
  Imaging Inc. (notofonts/ol-chiki), for Ol Chiki;
- Noto Sans Sora Sompeng, designed by the Monotype Design Team and David Williams and made by
  Monotype Imaging Inc. (notofonts/sora-sompeng), for Sora Sompeng;
- Noto Serif Tibetan, designed by the Monotype Design Team and made by Monotype Imaging Inc.
  (notofonts/tibetan), for the Svasti signs;
- Noto Sans Symbols 2, designed by the Monotype Design Team and made by Monotype Imaging Inc.
  (notofonts/symbols), for symbols;
- Noto Sans Math, designed by the Monotype Design Team, Delve Withrington and Jeff Kellem and made
  by Monotype Imaging Inc. and Delve Fonts LLC (notofonts/math), for mathematical signs.

Each borrowed Noto font is drawn at one uniform size per style, so that its letters and signs stand
as tall as Nirmala UI's, with each complex script's OpenType shaping tables merged. None of the
licenses reserve a font name. [`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in
them.

## Use

The two faces are in [`files/`](files): `NotoIndicCF-Regular.ttf` and `NotoIndicCF-Bold.ttf`. A
Rust program compiles them in with the crate `compatifont-fonts` and its feature `noto-indic-cf`:

```toml
compatifont-fonts = { git = "https://github.com/osolmaz/compatifont", rev = "<commit>", features = ["noto-indic-cf"] }
```

The font is not released yet; each build is a draft, named in [`BUILD.toml`](BUILD.toml).

## Build

`python3 -I -B tools/fonts.py build noto-indic-cf --draft N --office DIR` builds it from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device) and the bases, from the
repository's root, and writes the record [`BUILD.toml`](BUILD.toml) of every input.
`python3 -I -B tools/fonts.py check noto-indic-cf --office DIR` builds it again from that record and
fails unless every byte is equal.

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
