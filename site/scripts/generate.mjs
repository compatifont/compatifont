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
import { mainEntry, readCatalog } from "./catalog.mjs";
import { fontPage } from "./font-page.mjs";
import { homePage } from "./home-page.mjs";
import { readWordmark } from "./layout.mjs";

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

const catalog = readCatalog(repoDir);
const wordmark = readWordmark(siteDir);

writeFileSync(path.join(siteDir, "index.html"), homePage(catalog, wordmark).text);

const pagesDir = path.join(siteDir, "fonts");
rmSync(pagesDir, { recursive: true, force: true });
for (const font of catalog.fonts) {
  const dir = path.join(pagesDir, font.slug);
  mkdirSync(dir, { recursive: true });
  writeFileSync(path.join(dir, "index.html"), fontPage(font, catalog.fonts, wordmark).text);
}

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
