# `@compatifont/fonts`

Lightweight JavaScript/TypeScript catalog and SHA-256-verified fetcher for [Compatifont](https://github.com/osolmaz/compatifont) open fonts (`OFL-1.1`), metric-compatible with Microsoft Office fonts.

The npm package ships only the typed catalog metadata and fetcher (~10 KB) — no multi-megabyte `.ttf` files are bundled into your app. Fonts are downloaded on demand and verified against their exact SHA-256 checksums before being returned.

## Install

```sh
npm install @compatifont/fonts
```

## Use with `@f-office/wasm`

```ts
import { init, Renderer, loadFontsFor } from "@f-office/wasm";
import { fontFetcher } from "@compatifont/fonts";

await init();
const renderer = new Renderer();
await loadFontsFor(renderer, docxBytes, fontFetcher());

const doc = renderer.openDocx(docxBytes);
const page = doc.renderPage(0, 144);
```

## Self-hosting fonts

Download the `.ttf` files from the [Compatifont GitHub Release](https://github.com/osolmaz/compatifont/releases) (or mirror `fonts/<slug>/files/*.ttf`) and pass your own `baseUrl`:

```ts
const fetchFont = fontFetcher({
  baseUrl: "https://static.example.com/compatifont/fonts",
});
```

## API

- `CATALOG`: typed array of all 13 Compatifont families (`slug`, `familyName`, `version`, `spdxLicense`, `files`, `compatibleWith`).
- `resolveFamily(name)`: resolves a Compatifont name (`"Celeborn CF"`, `"celeborn-cf"`) or matched Microsoft Office family name (`"Calibri"`, `"Arial"`, `"Times New Roman"`, `"Cambria"`, `"Aptos"`, `"Courier New"`, `"Georgia"`, `"Segoe UI"`, `"Comic Sans MS"`, `"Symbol"`, etc.) to its `FontFamily` entry.
- `fontFetcher(options?)`: returns `(family: string) => Promise<Uint8Array[] | null>`, with in-memory caching (`cache: true`) and Web Crypto SHA-256 verification (`verify: true`) enabled by default.
- `fontUrl(family, file, baseUrl?)`: returns the full download URL for one `.ttf` face.

## License

- Package code: `MIT`
- Downloaded font files: `OFL-1.1` (SIL Open Font License 1.1)
