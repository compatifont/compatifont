# Noto Gothic JP CF

<p align="center"><img src="cover.svg" alt="Noto Gothic JP CF" width="880"></p>

Noto Gothic JP CF is an open font that tracks the layout of MS Gothic (Regular). Its outlines are its
own, instantiated from open Noto and partner bases at the exact stroke weight that matches
MS Gothic, and every value of MS Gothic that a layout reads — horizontal advances, vertical metrics (`vhea` and `vmtx`), and line values — is
MS Gothic's, so a document set in MS Gothic breaks its lines and pages in the same places
with Noto Gothic JP CF. Its checks in [`checks/`](checks) name the version of MS Gothic that it
matches.

## Credits

Noto Gothic JP CF is drawn from:

- NotoSansCJKjp (`notofonts/noto-cjk Sans2.004`), designed by Adobe and Google,
  instantiated at `wght=435` for Japanese Kanji, Kana, and punctuation;
- Noto Sans Mono Variable Font (`google/fonts` `ofl/notosansmono`), instantiated at `wdth=62.5`, `wght=424` (scaled `1.000×`) for half-width fixed-pitch ASCII Latin;
- Noto Sans Symbols (`notofonts/symbols` 2.003) and Noto Sans Symbols 2 (`notofonts/symbols`
  2.008), for symbols that the primary base lacks.

Noto Gothic JP CF uses none of its bases' reserved font names; they reserve none.
[`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in them.

## Use

Because East Asian fonts are multi-megabyte binaries, the built `.ttf` face
(`NotoGothicJPCF-Regular.ttf`) is hosted in the public Hugging Face Bucket
[`osolmaz/compatifont`](https://huggingface.co/buckets/osolmaz/compatifont) under
`fonts/noto-gothic-jp-cf/files/` and verified against [`SHA256SUMS`](SHA256SUMS) when building
`cdn.compatifont.com` or fetching via `@compatifont/fonts`.

## Build

`python3 -I -B tools/fonts.py build noto-gothic-jp-cf --draft 1 --office DIR` builds the face from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device), and the SHA-256-verified
bases fetched from `osolmaz/compatifont`, and writes [`BUILD.toml`](BUILD.toml) and
[`SHA256SUMS`](SHA256SUMS).

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
