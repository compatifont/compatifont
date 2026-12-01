# Noto Clean SC CF

<p align="center"><img src="cover.svg" alt="Noto Clean SC CF" width="880"></p>

Noto Clean SC CF is an open font that tracks the layout of DengXian (Regular and Bold). Its
outlines are its own, instantiated from the Noto Sans CJK and Noto Sans variable fonts at the exact
stroke weights that match DengXian, and every value of DengXian that a layout reads —
horizontal advances, vertical metrics (`vhea` and `vmtx`), `hdmx`, `LTSH`, and line values — is DengXian's, so a document set in DengXian breaks its lines and
pages in the same places with Noto Clean SC CF. Its checks in [`checks/`](checks) name the version of
DengXian that it matches.

## Credits

Noto Clean SC CF is drawn from:

- NotoSansCJKsc (`notofonts/noto-cjk` Sans2.004), designed by Adobe and
  Google, instantiated at `wght=326` (Regular) and `wght=477` (Bold) for
  Simplified Chinese Hanzi and punctuation;
- Noto Sans Variable Font (`google/fonts` `ofl/notosans`), instantiated at `wdth=92`,
  `wght=340` (Regular) and `wght=598` (Bold), scaled uniformly `0.909×`
  for ASCII Latin matching DengXian's cap height and Latin stroke thickness;
- Noto Sans Mono Variable Font (`google/fonts` `ofl/notosansmono`), instantiated at `wdth=62.5`, `wght=334` (Regular) and `wght=640` (Bold), scaled `0.909×`, for DengXian's narrow percent sign (`U+0025`);
- Noto Sans Symbols (`notofonts/symbols` 2.003) and Noto Sans Symbols 2 (`notofonts/symbols`
  2.008), for symbols that the primary base lacks.

Noto Clean SC CF uses none of its bases' reserved font names; they reserve none.
[`FONTLOG.txt`](FONTLOG.txt) tells what this repository changed in them.

## Use

Because East Asian fonts are multi-megabyte binaries, the built `.ttf` faces
(`NotoCleanSCCF-Regular.ttf` and `NotoCleanSCCF-Bold.ttf`) are hosted in the public Hugging Face Bucket
[`osolmaz/compatifont`](https://huggingface.co/buckets/osolmaz/compatifont) under
`fonts/noto-clean-sc-cf/files/` and verified against [`SHA256SUMS`](SHA256SUMS) when building
`cdn.compatifont.com` or fetching via `@compatifont/fonts`.

## Build

`python3 -I -B tools/fonts.py build noto-clean-sc-cf --draft 1 --office DIR` builds both faces from
[`recipe.toml`](recipe.toml), the device data in [`device/`](device), and the SHA-256-verified
variable bases fetched from `osolmaz/compatifont`, and writes [`BUILD.toml`](BUILD.toml) and
[`SHA256SUMS`](SHA256SUMS).

## License

SIL Open Font License 1.1, in [`OFL.txt`](OFL.txt).
