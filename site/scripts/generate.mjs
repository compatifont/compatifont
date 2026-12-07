#!/usr/bin/env node
// @ts-check
/**
 * Writes the site's pages from the repository: `index.html`, `fonts/<font>/index.html` for each
 * published font, `src/catalog.generated.ts` for the page scripts, and `public/og.png` from the
 * README cover. Vite builds `dist/` from them.
 */
import { copyFileSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { CDN, REPOSITORY, mainEntry, readCatalog } from "./catalog.mjs";
import { fontPage } from "./font-page.mjs";
import { homePage } from "./home-page.mjs";
import { html, list } from "./html.mjs";
import { SITE, document, readWordmark } from "./layout.mjs";

const siteDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const repoDir = path.resolve(siteDir, "..");

/** What the page scripts need: the faces to load and the matched font to compare with. */
function clientCatalog(/** @type {readonly import("./catalog.mjs").Font[]} */ fonts) {
  return fonts.map((font) => {
    const main = mainEntry(font);
    return {
      slug: font.slug,
      familyName: font.familyName,
      matched: font.replaces,
      matchedVersion: main?.check?.matchedVersion ?? null,
      scripts: main?.check?.scripts ?? [],
      faces: font.faces.map((face) => ({
        subfamilyName: face.subfamilyName,
        matchedSubfamily: main?.subfamilies[face.subfamilyName] ?? null,
        weight: face.weight,
        style: face.style,
        url: face.url,
      })),
    };
  });
}

/** Standalone 404 page so Cloudflare Pages returns HTTP 404 instead of SPA-fallback 200. */
function notFoundPage(
  /** @type {readonly import("./catalog.mjs").Font[]} */ fonts,
  /** @type {import("./html.mjs").Html} */ wordmark,
) {
  const body = html`<section class="opening" aria-labelledby="page-title">
    <h1 id="page-title">Page not found</h1>
    <p class="lead">
      No Compatifont page exists at this address. Browse all ${fonts.length} open font replacements
      on the home page.
    </p>
    <p class="actions">
      <a href="/">Go to Compatifont home</a>
      <a href="/#fonts">Browse all ${fonts.length} fonts</a>
    </p>
  </section>`;
  return document({
    title: "Page not found — Compatifont",
    description:
      "The requested Compatifont page could not be found. Browse all open metric-compatible replacements for Windows and Office fonts.",
    robots: "noindex",
    body,
    wordmark,
    fonts,
  });
}

/** Generate sitemap.xml covering the home page and every canonical font page. */
function buildSitemap(/** @type {readonly import("./catalog.mjs").Font[]} */ fonts) {
  const urls = [`${SITE}/`, ...fonts.map((font) => `${SITE}/fonts/${font.slug}/`)];
  const entries = urls.map((loc) => `  <url>\n    <loc>${loc}</loc>\n  </url>`).join("\n");
  return `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${entries}\n</urlset>\n`;
}

/** Generate llms.txt summarizing Compatifont and every published font family for AI tools. */
function buildLlmsTxt(/** @type {readonly import("./catalog.mjs").Font[]} */ fonts) {
  const lines = [
    "# Compatifont",
    "",
    "> Metric-compatible open fonts (SIL Open Font License 1.1) replacing Windows and Microsoft Office fonts with matching advance widths and line heights, plus a compatibility specification and checker.",
    "",
    `- Site: ${SITE}/`,
    `- Source: ${REPOSITORY}`,
    `- Static CDN (CORS-enabled, SHA-256 verified): ${CDN}/catalog.json`,
    "- npm package: https://www.npmjs.com/package/@compatifont/fonts (`@compatifont/fonts`)",
    "- Rust crates: https://crates.io/crates/compatifont-fonts (`compatifont`, `compatifont-fonts`, `compatifont-cli`)",
    `- Specification: ${REPOSITORY}/blob/main/docs/SPEC.md`,
    "",
    `## Published Font Families (${fonts.length})`,
    "",
  ];
  for (const font of fonts) {
    const target = font.replaces ?? list(font.standsInFor);
    lines.push(
      `- [${font.familyName}](${SITE}/fonts/${font.slug}/): replaces ${target} (${font.faces.length} styles, v${font.version})`,
    );
  }
  lines.push("");
  return lines.join("\n");
}

const catalog = readCatalog(repoDir);
const wordmark = readWordmark(siteDir);

writeFileSync(path.join(siteDir, "index.html"), homePage(catalog, wordmark).text);
writeFileSync(path.join(siteDir, "404.html"), notFoundPage(catalog.fonts, wordmark).text);

const pagesDir = path.join(siteDir, "fonts");
rmSync(pagesDir, { recursive: true, force: true });
for (const font of catalog.fonts) {
  const dir = path.join(pagesDir, font.slug);
  mkdirSync(dir, { recursive: true });
  writeFileSync(path.join(dir, "index.html"), fontPage(font, catalog.fonts, wordmark).text);
}

writeFileSync(path.join(siteDir, "public", "sitemap.xml"), buildSitemap(catalog.fonts));
writeFileSync(path.join(siteDir, "public", "llms.txt"), buildLlmsTxt(catalog.fonts));

const client = `// Written by site/scripts/generate.mjs from fonts/*/compatifont.toml and the checks.
export interface CatalogFace {
  readonly subfamilyName: string;
  readonly matchedSubfamily: string | null;
  readonly weight: number;
  readonly style: "normal" | "italic";
  readonly url: string;
}

export interface CatalogFont {
  readonly slug: string;
  readonly familyName: string;
  readonly matched: string | null;
  readonly matchedVersion: string | null;
  readonly scripts: readonly string[];
  readonly faces: readonly CatalogFace[];
}

export const FONTS: readonly CatalogFont[] = ${JSON.stringify(clientCatalog(catalog.fonts), null, 2)};
`;
writeFileSync(path.join(siteDir, "src", "catalog.generated.ts"), client);

copyFileSync(path.join(repoDir, "docs", "cover.png"), path.join(siteDir, "public", "og.png"));

console.log(`Wrote the home page and ${catalog.fonts.length} font pages.`);
