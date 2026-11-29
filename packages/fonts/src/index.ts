import { CATALOG, PACKAGE_VERSION } from "./catalog.generated.js";

export { CATALOG, PACKAGE_VERSION };

/** Default git tag used for CDN font downloads. */
export const DEFAULT_REF = `v${PACKAGE_VERSION}`;

/** Default jsDelivr base URL serving verified Compatifont `.ttf` files. */
export const DEFAULT_BASE_URL = `https://cdn.jsdelivr.net/gh/osolmaz/compatifont@${DEFAULT_REF}/fonts`;

/** Metadata for one `.ttf` face inside a Compatifont family. */
export interface FontFile {
  readonly filename: string;
  readonly subfamilyName: string;
  readonly fullName: string;
  readonly postScriptName: string;
  readonly weight: number;
  readonly style: "normal" | "italic" | "oblique";
  readonly sha256: string;
  readonly bytes: number;
}

/** A Microsoft Office font family and version matched by a Compatifont family. */
export interface CompatibleTarget {
  readonly familyName: string;
  readonly version: string;
}

/** One Compatifont open-font family entry in {@link CATALOG}. */
export interface FontFamily {
  readonly slug: string;
  readonly familyName: string;
  readonly version: string;
  readonly spdxLicense: string;
  readonly files: readonly FontFile[];
  readonly compatibleWith: readonly CompatibleTarget[];
}

/** Options for {@link fontFetcher}. */
export interface FontFetcherOptions {
  /** Base URL containing `<slug>/files/<filename>.ttf` (defaults to {@link DEFAULT_BASE_URL}). */
  readonly baseUrl?: string;
  /** Verify every downloaded `.ttf` against its catalog SHA-256 checksum (default `true`). */
  readonly verify?: boolean;
  /** Custom `fetch` implementation (defaults to `globalThis.fetch`). */
  readonly fetch?: typeof globalThis.fetch;
  /** Cache downloaded font families in memory across calls (default `true`). */
  readonly cache?: boolean;
}

/** Function signature compatible with `@f-office/wasm`'s `loadFontsFor`. */
export type FontFetcher = (family: string) => Promise<Uint8Array[] | null>;

const SYMBOL_ALIASES: readonly string[] = [
  "symbol",
  "wingdings",
  "wingdings 2",
  "wingdings 3",
  "webdings",
];

function normalizeName(name: string): string {
  return name
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim()
    .toLowerCase();
}

const INDEX: ReadonlyMap<string, FontFamily> = (() => {
  const map = new Map<string, FontFamily>();
  for (const family of CATALOG) {
    map.set(normalizeName(family.slug), family);
    map.set(normalizeName(family.familyName), family);
    for (const target of family.compatibleWith) {
      const key = normalizeName(target.familyName);
      if (!map.has(key)) {
        map.set(key, family);
      }
    }
    if (family.slug === "noto-symbols-cf") {
      for (const alias of SYMBOL_ALIASES) {
        if (!map.has(alias)) {
          map.set(alias, family);
        }
      }
    }
  }
  return map;
})();

/**
 * Resolves a Compatifont family name (`"Celeborn CF"`, `"celeborn-cf"`), accent-folded spelling
 * (`"Curunir CF"`), or compatible Microsoft Office family name (`"Calibri"`, `"Arial"`,
 * `"Times New Roman"`, `"Cambria"`, `"Aptos"`, `"Symbol"`, etc.) to its catalog entry.
 */
export function resolveFamily(name: string): FontFamily | undefined {
  return INDEX.get(normalizeName(name));
}

/** Returns the full download URL for one `.ttf` face. */
export function fontUrl(
  family: FontFamily,
  file: FontFile,
  baseUrl: string = DEFAULT_BASE_URL,
): string {
  const trimmed = baseUrl.endsWith("/") ? baseUrl.slice(0, -1) : baseUrl;
  return `${trimmed}/${family.slug}/files/${file.filename}`;
}

async function sha256Hex(bytes: Uint8Array): Promise<string> {
  const copy = new Uint8Array(bytes.byteLength);
  copy.set(bytes);
  const digest = await globalThis.crypto.subtle.digest("SHA-256", copy.buffer);
  return Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, "0")).join("");
}

/**
 * Creates an async font fetcher directly compatible with `@f-office/wasm`'s `loadFontsFor`.
 *
 * Unknown families return `null` so callers can fall through to other font sources.
 */
export function fontFetcher(options: FontFetcherOptions = {}): FontFetcher {
  const baseUrl = options.baseUrl ?? DEFAULT_BASE_URL;
  const verify = options.verify ?? true;
  const useCache = options.cache ?? true;
  const fetchImpl = options.fetch ?? globalThis.fetch;
  const cache = new Map<string, Promise<Uint8Array[]>>();

  const downloadFamily = async (family: FontFamily): Promise<Uint8Array[]> => {
    return Promise.all(
      family.files.map(async (file) => {
        const url = fontUrl(family, file, baseUrl);
        const response = await fetchImpl(url);
        if (!response.ok) {
          throw new Error(
            `Failed to fetch Compatifont face ${file.filename} from ${url}: HTTP ${response.status}`,
          );
        }
        const bytes = new Uint8Array(await response.arrayBuffer());
        if (verify) {
          const actual = await sha256Hex(bytes);
          if (actual !== file.sha256) {
            throw new Error(
              `SHA-256 mismatch for ${file.filename}: expected ${file.sha256}, got ${actual}`,
            );
          }
        }
        return bytes;
      }),
    );
  };

  return async (name: string): Promise<Uint8Array[] | null> => {
    const family = resolveFamily(name);
    if (!family) {
      return null;
    }
    if (!useCache) {
      return downloadFamily(family);
    }
    let pending = cache.get(family.slug);
    if (!pending) {
      pending = downloadFamily(family).catch((err: unknown) => {
        cache.delete(family.slug);
        throw err;
      });
      cache.set(family.slug, pending);
    }
    return pending;
  };
}
