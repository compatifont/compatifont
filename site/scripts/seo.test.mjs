// @ts-check
import assert from "node:assert/strict";
import { existsSync, readFileSync, statSync } from "node:fs";
import path from "node:path";
import { describe, it } from "node:test";
import { fileURLToPath } from "node:url";
import { readCatalog } from "./catalog.mjs";
import { SITE } from "./layout.mjs";

const siteDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const repoDir = path.resolve(siteDir, "..");
const distDir = path.join(siteDir, "dist");

/** @param {string} relPath */
function readDist(relPath) {
  const full = path.join(distDir, relPath);
  assert.ok(existsSync(full), `Expected built file ${relPath} to exist in site/dist`);
  return readFileSync(full, "utf8");
}

/** @param {string} html */
function extractMetaDescription(html) {
  const match = /<meta\s+name="description"\s+content="([^"]*)"/.exec(html);
  assert.ok(match && match[1] !== undefined, "Missing <meta name=\"description\">");
  return match[1];
}

/** @param {string} html */
function extractCanonical(html) {
  const match = /<link\s+rel="canonical"\s+href="([^"]*)"/.exec(html);
  return match?.[1] ?? null;
}

/** @param {string} html */
function extractJsonLd(html) {
  const matches = [...html.matchAll(/<script\s+type="application\/ld\+json">([\s\S]*?)<\/script>/g)];
  assert.ok(matches.length >= 1, "Expected at least one application/ld+json script");
  return matches.map((m) => JSON.parse(m[1] ?? "{}"));
}

describe("compatifont.com technical SEO", () => {
  const { fonts } = readCatalog(repoDir);

  it("emits robots.txt, sitemap.xml, llms.txt, favicon.ico, og.png, and 404.html", () => {
    const robots = readDist("robots.txt");
    assert.match(robots, /^User-agent: \*/m);
    assert.match(robots, new RegExp(`Sitemap: ${SITE}/sitemap\\.xml`));

    const sitemap = readDist("sitemap.xml");
    const locs = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);
    const expectedLocs = [`${SITE}/`, ...fonts.map((f) => `${SITE}/fonts/${f.slug}`)];
    assert.deepEqual(locs, expectedLocs);

    const llms = readDist("llms.txt");
    assert.match(llms, /^# Compatifont/m);
    assert.match(llms, /cdn\.compatifont\.com/);
    for (const font of fonts) {
      assert.ok(llms.includes(`${SITE}/fonts/${font.slug})`), `llms.txt missing ${font.slug}`);
    }

    for (const asset of ["favicon.ico", "favicon.svg", "og.png"]) {
      const p = path.join(distDir, asset);
      assert.ok(existsSync(p) && statSync(p).size > 0, `Expected non-empty ${asset}`);
    }

    const notFound = readDist("404.html");
    assert.match(notFound, /<meta\s+name="robots"\s+content="noindex"/);
    assert.equal(extractCanonical(notFound), null, "404.html must not emit a canonical URL");
  });

  it("checks metadata, canonical, social tags, single H1, and JSON-LD on home and all font pages", () => {
    const pages = [
      { rel: "index.html", expectedCanonical: `${SITE}/` },
      ...fonts.map((f) => ({
        rel: `fonts/${f.slug}.html`,
        expectedCanonical: `${SITE}/fonts/${f.slug}`,
      })),
    ];

    for (const { rel, expectedCanonical } of pages) {
      const html = readDist(rel);

      assert.doesNotMatch(
        html,
        /href="\/fonts\/[^"]+\/"/,
        `${rel}: font links must not carry a trailing slash`,
      );

      const titleMatch = /<title>([^<]*)<\/title>/.exec(html);
      assert.ok(titleMatch && titleMatch[1], `${rel}: missing <title>`);
      const maxTitleLen = rel.startsWith("fonts/") ? 60 : 70;
      assert.ok(
        titleMatch[1].length <= maxTitleLen,
        `${rel}: title too long (${titleMatch[1].length} > ${maxTitleLen}): ${titleMatch[1]}`,
      );

      const fontPreloads = [...html.matchAll(/<link\s+rel="preload"[^>]*as="font"[^>]*>/g)];
      assert.equal(fontPreloads.length, 1, `${rel}: expected 1 font preload, got ${fontPreloads.length}`);
      assert.match(fontPreloads[0]?.[0] ?? "", /ArimoCF-Regular\.woff2/, `${rel}: preload must target ArimoCF-Regular.woff2`);
      assert.match(html, /href="https:\/\/f-office\.org"/, `${rel}: missing footer link to f-office.org`);

      if (rel.startsWith("fonts/")) {
        assert.match(html, /<nav[^>]*aria-label="Breadcrumb"/, `${rel}: missing visible breadcrumb nav`);
        assert.match(
          html,
          /<h1[^>]*>[\s\S]*open replacement for[\s\S]*<\/h1>/,
          `${rel}: H1 must name the replaced font`,
        );
      }

      const desc = extractMetaDescription(html);
      assert.ok(
        desc.length >= 50 && desc.length <= 160,
        `${rel}: meta description length ${desc.length} out of [50, 160]: ${desc}`,
      );

      assert.equal(extractCanonical(html), expectedCanonical, `${rel}: canonical mismatch`);

      const h1Matches = html.match(/<h1\b/g) ?? [];
      assert.equal(h1Matches.length, 1, `${rel}: expected exactly 1 <h1>, got ${h1Matches.length}`);

      assert.match(html, /rel="icon" href="\/favicon\.ico"/, `${rel}: missing favicon.ico link`);
      assert.match(html, /property="og:site_name" content="Compatifont"/, `${rel}: missing og:site_name`);
      assert.match(html, /property="og:image" content="https:\/\/compatifont\.com\/og\.png"/, `${rel}: missing og:image`);
      assert.match(html, /name="twitter:card" content="summary_large_image"/, `${rel}: missing twitter:card`);

      const schemas = extractJsonLd(html);
      assert.equal(schemas[0]["@context"], "https://schema.org", `${rel}: invalid JSON-LD @context`);
    }
  });
});
