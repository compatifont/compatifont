# Noto Serif TC CF

<p align="center"><img src="cover.svg" alt="Noto Serif TC CF" width="880"></p>

Noto Serif TC CF is an open font that tracks the layout of PMingLiU (Regular). Its outlines are its
own, instantiated from open Noto and partner bases at the exact stroke weight that matches
PMingLiU, and every value of PMingLiU that a layout reads — horizontal advances, vertical metrics (`vhea` and `vmtx`), and line values — is
PMingLiU's, so a document set in PMingLiU breaks its lines and pages in the same places
with Noto Serif TC CF. Its checks in [`checks/`](checks) name the version of PMingLiU that it
matches.

## Credits

Noto Serif TC CF is drawn from:

- NotoSerifCJKtc (`notofonts/noto-cjk Serif2.003`), designed by Adobe and Google,
  instantiated at `wght=200` for Traditional Chinese Hanzi and punctuation;
- Noto Serif Variable Font (`google/fonts` `ofl/notoserif`), instantiated at `wdth=85`, `wght=295` (scaled uniformly `0.923×`) for narrow proportional serif ASCII Latin;
- Noto Sans Symbols (`notofonts/symbols` 2.003) and Noto Sans Symbols 2 (`notofonts/symbols`
  2.008), for symbols that the primary base lacks.

Noto Serif TC CF uses none of its bases' reserved font names; they reserve none.
[`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in them.

## Use

Because East Asian fonts are multi-megabyte binaries, the built `.ttf` face
(`NotoSerifTCCF-Regular.ttf`) is hosted in the public Hugging Face Bucket
[`osolmaz/compatifont`](https://huggingface.co/buckets/osolmaz/compatifont) under
`fonts/noto-serif-tc-cf/files/` and verified against [`SHA256SUMS`](SHA256SUMS) when building
`cdn.compatifont.com` or fetching via `@compatifont/fonts`.

## Build

`python3 -I -B tools/fonts.py build noto-serif-tc-cf --draft 1 --office DIR` builds the face from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device), and the SHA-256-verified
bases fetched from `osolmaz/compatifont`, and writes [`BUILD.toml`](BUILD.toml) and
[`SHA256SUMS`](SHA256SUMS).

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
