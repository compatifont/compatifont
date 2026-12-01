# Noto Sans SC CF

<p align="center"><img src="cover.svg" alt="Noto Sans SC CF" width="880"></p>

Noto Sans SC CF is an open font that tracks the layout of Microsoft YaHei (Regular and Bold). Its
outlines are its own, instantiated from the Noto Sans CJK and Noto Sans variable fonts at the exact
stroke weights that match Microsoft YaHei, and every value of Microsoft YaHei that a layout reads —
horizontal advances, `kern` table pairs, vertical metrics (`vhea` and `vmtx`), `hdmx`, `LTSH`, `VDMX`, and line values — is Microsoft YaHei's, so a document set in Microsoft YaHei breaks its lines and
pages in the same places with Noto Sans SC CF. Its checks in [`checks/`](checks) name the version of
Microsoft YaHei that it matches.

## Credits

Noto Sans SC CF is drawn from:

- NotoSansCJKsc (`notofonts/noto-cjk` Sans2.004), designed by Adobe and
  Google, instantiated at `wght=412` (Regular) and `wght=798` (Bold) for
  Simplified Chinese Hanzi and punctuation;
- Noto Sans Variable Font (`google/fonts` `ofl/notosans`), instantiated at `wdth=100`,
  `wght=412` (Regular) and `wght=691` (Bold), scaled uniformly `1.059×`
  for ASCII Latin matching Microsoft YaHei's cap height and Latin stroke thickness;
- Noto Sans Symbols (`notofonts/symbols` 2.003) and Noto Sans Symbols 2 (`notofonts/symbols`
  2.008), for symbols that the primary base lacks.

Noto Sans SC CF uses none of its bases' reserved font names; they reserve none.
[`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in them.

## Use

Because East Asian fonts are multi-megabyte binaries, the built `.ttf` faces
(`NotoSansSCCF-Regular.ttf` and `NotoSansSCCF-Bold.ttf`) are hosted in the public Hugging Face Bucket
[`osolmaz/compatifont`](https://huggingface.co/buckets/osolmaz/compatifont) under
`fonts/noto-sans-sc-cf/files/` and verified against [`SHA256SUMS`](SHA256SUMS) when building
`cdn.compatifont.com` or fetching via `@compatifont/fonts`.

## Build

`python3 -I -B tools/fonts.py build noto-sans-sc-cf --draft 1 --office DIR` builds both faces from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device), and the SHA-256-verified
variable bases fetched from `osolmaz/compatifont`, and writes [`BUILD.toml`](BUILD.toml) and
[`SHA256SUMS`](SHA256SUMS).

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
