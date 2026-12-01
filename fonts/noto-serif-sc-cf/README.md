# Noto Serif SC CF

<p align="center"><img src="cover.svg" alt="Noto Serif SC CF" width="880"></p>

Noto Serif SC CF is an open font that tracks the layout of SimSun (Regular). Its outlines are its
own, instantiated from open Noto and partner bases at the exact stroke weight that matches
SimSun, and every value of SimSun that a layout reads — horizontal advances, vertical metrics (`vhea` and `vmtx`), and line values — is
SimSun's, so a document set in SimSun breaks its lines and pages in the same places
with Noto Serif SC CF. Its checks in [`checks/`](checks) name the version of SimSun that it
matches.

## Credits

Noto Serif SC CF is drawn from:

- NotoSerifCJKsc (`notofonts/noto-cjk Serif2.003`), designed by Adobe and Google,
  instantiated at `wght=255` for Simplified Chinese Hanzi and punctuation;
- BIZ UDMincho (`googlefonts/morisawa-biz-ud-mincho` 1.001, scaled uniformly `0.900×`) for half-width fixed-pitch serif ASCII Latin;
- Noto Sans Symbols (`notofonts/symbols` 2.003) and Noto Sans Symbols 2 (`notofonts/symbols`
  2.008), for symbols that the primary base lacks.

Noto Serif SC CF uses none of its bases' reserved font names; they reserve none.
[`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in them.

## Use

Because East Asian fonts are multi-megabyte binaries, the built `.ttf` face
(`NotoSerifSCCF-Regular.ttf`) is hosted in the public Hugging Face Bucket
[`osolmaz/compatifont`](https://huggingface.co/buckets/osolmaz/compatifont) under
`fonts/noto-serif-sc-cf/files/` and verified against [`SHA256SUMS`](SHA256SUMS) when building
`cdn.compatifont.com` or fetching via `@compatifont/fonts`.

## Build

`python3 -I -B tools/fonts.py build noto-serif-sc-cf --draft 1 --office DIR` builds the face from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device), and the SHA-256-verified
bases fetched from `osolmaz/compatifont`, and writes [`BUILD.toml`](BUILD.toml) and
[`SHA256SUMS`](SHA256SUMS).

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
