#!/usr/bin/env node
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { CATALOG, fontFetcher, fontUrl, resolveFamily } from "../dist/index.js";

const scriptsDir = path.dirname(fileURLToPath(import.meta.url));
const repoDir = path.resolve(scriptsDir, "..", "..", "..");

assert.equal(CATALOG.length, 13, "expected 13 Compatifont families");
assert.equal(resolveFamily("Calibri")?.slug, "celeborn-cf");
assert.equal(resolveFamily("Arial")?.slug, "arimo-cf");
assert.equal(resolveFamily("Times New Roman")?.slug, "tinos-cf");
assert.equal(resolveFamily("Curunir CF")?.slug, "curunir-cf");
assert.equal(resolveFamily("Symbol")?.slug, "noto-symbols-cf");
assert.equal(resolveFamily("Unknown Font Name"), undefined);

// Verify fetcher downloads, checks SHA-256, and caches cleanly using local files as a mock fetch.
let calls = 0;
const localFetch = async (url) => {
  calls += 1;
  const rel = new URL(url).pathname.replace(/^\/local\//, "");
  const buf = readFileSync(path.join(repoDir, "fonts", rel));
  return new Response(buf, { status: 200 });
};

const fetchFont = fontFetcher({
  baseUrl: "https://example.test/local",
  fetch: localFetch,
});

const calibri = await fetchFont("Calibri");
assert.ok(calibri && calibri.length === 4, "Calibri should resolve 4 faces");
assert.equal(calls, 4);

const cached = await fetchFont("Celeborn CF");
assert.ok(cached && cached.length === 4);
assert.equal(calls, 4, "second fetch of same family should hit memory cache");

assert.equal(await fetchFont("NoSuchFamily"), null);

// Verify corrupted payload is rejected when verify=true.
const badFetch = fontFetcher({
  baseUrl: "https://example.test/local",
  fetch: async () => new Response(new Uint8Array([1, 2, 3, 4]), { status: 200 }),
});
await assert.rejects(() => badFetch("Symbol"), /SHA-256 mismatch/);

const arimo = resolveFamily("Arial");
assert.ok(arimo);
assert.match(fontUrl(arimo, arimo.files[0]), /arimo-cf\/files\/ArimoCF-Regular\.ttf$/);

console.log(`@compatifont/fonts smoke test passed (${CATALOG.length} families, SHA-256 verified).`);
