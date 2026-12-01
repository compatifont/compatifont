# Noto Sans JP CF

<p align="center"><img src="cover.svg" alt="Noto Sans JP CF" width="880"></p>

Noto Sans JP CF is an open font that tracks the layout of Yu Gothic (Regular and Bold). Its
outlines are its own, instantiated from the Noto Sans CJK JP and Noto Sans variable fonts at the
exact stroke weights that match Yu Gothic, and every value of Yu Gothic that a layout reads — each
glyph's advance, GPOS kerning, vertical metrics (`vhea` and `vmtx`), and line values — is Yu
Gothic's, so a document set in Yu Gothic breaks its lines and pages in the same places with Noto
Sans JP CF. Its checks in [`checks/`](checks) name the version of Yu Gothic that it matches.

## Credits

Noto Sans JP CF is drawn from:

- Noto Sans CJK JP, designed by Adobe and Google (`notofonts/noto-cjk` Sans2.004), instantiated at
  `wght=280` (Regular) and `wght=563` (Bold) for Japanese Kanji, Kana, and punctuation;
- Noto Sans Variable Font (`google/fonts` `ofl/notosans`), instantiated at `wdth=97`, `wght=309`
  (Regular, scaled uniformly `1.052×`) and `wght=543` (Bold, scaled uniformly `1.084×`) for ASCII
  Latin matching Yu Gothic's cap height and Latin stroke thickness;
- Noto Sans Symbols (`notofonts/symbols` 2.003) and Noto Sans Symbols 2 (`notofonts/symbols`
  2.008), for symbols that Noto Sans CJK JP lacks.

Noto Sans JP CF uses none of its bases' reserved font names; they reserve none.
[`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in them.

## Use

Because East Asian fonts are multi-megabyte binaries, the built `.ttf` faces
(`NotoSansJPCF-Regular.ttf` and `NotoSansJPCF-Bold.ttf`) are hosted in the public Hugging Face
Bucket [`osolmaz/compatifont`](https://huggingface.co/buckets/osolmaz/compatifont) under
`fonts/noto-sans-jp-cf/files/` and verified against [`SHA256SUMS`](SHA256SUMS) when building
`cdn.compatifont.com` or fetching via `@compatifont/fonts`.

## Build

`python3 -I -B tools/fonts.py build noto-sans-jp-cf --draft 1 --office DIR` builds both faces from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device), and the SHA-256-verified
variable bases fetched from `osolmaz/compatifont`, and writes [`BUILD.toml`](BUILD.toml) and
[`SHA256SUMS`](SHA256SUMS).

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
