# `@compatifont/fonts`

Lightweight JavaScript/TypeScript catalog, SHA-256-verified fetcher, and zero-dependency self-host sync CLI for [Compatifont](https://compatifont.com) open fonts (`OFL-1.1`), metric-compatible with Microsoft Office fonts.

The npm package ships only the typed catalog metadata, fetcher, and CLI (~20 KB) — no multi-megabyte `.ttf` files are bundled into your app. Fonts (Latin, Arabic, Hebrew, symbol, Southeast Asian, and East Asian families) are fetched on demand from the immutable Compatifont CDN (`https://cdn.compatifont.com`) or your own self-hosted mirror and verified against their exact SHA-256 checksums before being returned.

## Install

```sh
npm install @compatifont/fonts
```

## Use with `@f-office/core`

```ts
import { init, Renderer, loadFontsFor } from "@f-office/core";
import { fontFetcher } from "@compatifont/fonts";

await init();
const renderer = new Renderer();
await loadFontsFor(renderer, docxBytes, fontFetcher());

const doc = renderer.openDocx(docxBytes);
const page = doc.renderPage(0, 144);
```

## Self-hosting fonts

Use the built-in zero-dependency CLI to mirror verified `.ttf` files directly into your app's static folder (for example `public/fonts`), then point `fontFetcher` at your own origin:

```sh
# Mirror all published Compatifont families (SHA-256 verified)
npx @compatifont/fonts sync --out public/fonts

# Or mirror only the families your app needs (accepts Office or Compatifont names)
npx @compatifont/fonts sync --out public/fonts --families Calibri,Arial,"Times New Roman",SimSun,"Yu Gothic"
```

Then pass your static path as `baseUrl`:

```ts
const fetchFont = fontFetcher({
  baseUrl: "/fonts",
});
```

## API

- `CATALOG`: typed array of every published Compatifont family (`slug`, `familyName`, `version`, `spdxLicense`, `files`, `compatibleWith`).
- `resolveFamily(name)`: resolves a Compatifont name (`"Celeborn CF"`, `"celeborn-cf"`, `"Noto Serif SC CF"`, etc.) or matched Microsoft Office family name (`"Calibri"`, `"Arial"`, `"Times New Roman"`, `"Cambria"`, `"Aptos"`, `"Courier New"`, `"Georgia"`, `"Segoe UI"`, `"Comic Sans MS"`, `"Symbol"`, `"SimSun"`, `"SimHei"`, `"DengXian"`, `"Microsoft YaHei"`, `"Microsoft JhengHei"`, `"PMingLiU"`, `"Yu Gothic"`, `"MS Gothic"`, `"MS Mincho"`, `"Malgun Gothic"`, etc.) to its `FontFamily` entry.
- `fontFetcher(options?)`: returns `(family: string) => Promise<Uint8Array[] | null>`, with in-memory caching (`cache: true`) and Web Crypto SHA-256 verification (`verify: true`) enabled by default.
- `fontUrl(family, file, baseUrl?)`: returns the full download URL for one `.ttf` face.

## License

- Package code: `MIT`
- Downloaded font files: `OFL-1.1` (SIL Open Font License 1.1)
