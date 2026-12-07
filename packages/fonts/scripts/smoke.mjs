#!/usr/bin/env node
import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";

const execFileAsync = promisify(execFile);

import { CATALOG, DEFAULT_BASE_URL, fontFetcher, fontUrl, resolveFamily } from "../dist/index.js";
import { syncFonts } from "../dist/cli.js";

const scriptsDir = path.dirname(fileURLToPath(import.meta.url));
const repoDir = path.resolve(scriptsDir, "..", "..", "..");

assert.equal(CATALOG.length, 27, "expected 27 Compatifont families");
assert.equal(resolveFamily("Calibri")?.slug, "celeborn-cf");
assert.equal(resolveFamily("Arial")?.slug, "arimo-cf");
assert.equal(resolveFamily("Arial Black")?.slug, "arimo-black-cf");
assert.equal(resolveFamily("Tahoma")?.slug, "tulkas-cf");
assert.equal(resolveFamily("Verdana")?.slug, "varda-cf");
assert.equal(resolveFamily("Leelawadee UI")?.slug, "plumeria-cf");
assert.equal(resolveFamily("Times New Roman")?.slug, "tinos-cf");
assert.equal(resolveFamily("Curunir CF")?.slug, "curunir-cf");
assert.equal(resolveFamily("Symbol")?.slug, "noto-symbols-cf");
assert.equal(resolveFamily("Wingdings")?.slug, "noto-symbols-cf");
assert.equal(resolveFamily("Webdings")?.slug, "noto-symbols-cf");
assert.deepEqual(resolveFamily("Noto Symbols CF")?.standsInFor, [
  "Symbol",
  "Wingdings",
  "Wingdings 2",
  "Wingdings 3",
  "Webdings",
]);
assert.equal(resolveFamily("Yu Gothic")?.slug, "noto-sans-jp-cf");
assert.equal(resolveFamily("MS Gothic")?.slug, "noto-gothic-jp-cf");
assert.equal(resolveFamily("MS Mincho")?.slug, "noto-serif-jp-cf");
assert.equal(resolveFamily("SimSun")?.slug, "noto-serif-sc-cf");
assert.equal(resolveFamily("SimHei")?.slug, "noto-hei-sc-cf");
assert.equal(resolveFamily("PMingLiU")?.slug, "noto-serif-tc-cf");
assert.equal(resolveFamily("Microsoft YaHei")?.slug, "noto-sans-sc-cf");
assert.equal(resolveFamily("Microsoft JhengHei")?.slug, "noto-sans-tc-cf");
assert.equal(resolveFamily("DengXian")?.slug, "noto-clean-sc-cf");
assert.equal(resolveFamily("Malgun Gothic")?.slug, "noto-sans-kr-cf");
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
assert.equal(DEFAULT_BASE_URL, "https://cdn.compatifont.com/v0.3.0");
assert.equal(
  fontUrl(arimo, arimo.files[0]),
  "https://cdn.compatifont.com/v0.3.0/arimo-cf/files/ArimoCF-Regular.ttf",
);

assert.equal(resolveFamily("Tahoma")?.slug, "tulkas-cf");
assert.equal(resolveFamily("Verdana")?.slug, "varda-cf");
assert.equal(resolveFamily("Leelawadee UI")?.slug, "plumeria-cf");

// Verify zero-dep syncFonts() + CLI `sync` against a local HTTP mirror (no external network).
const server = http.createServer((req, res) => {
  const reqPath = (req.url ?? "").replace(/^\/+/, "");
  const filePath = path.join(repoDir, "fonts", reqPath);
  if (!existsSync(filePath)) {
    res.writeHead(404);
    res.end("not found");
    return;
  }
  res.writeHead(200, { "content-type": "font/ttf" });
  res.end(readFileSync(filePath));
});

await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
const addr = server.address();
const baseUrl = `http://127.0.0.1:${addr.port}`;
const tmpOut = mkdtempSync(path.join(os.tmpdir(), "compatifont-sync-"));
try {
  const first = await syncFonts({
    outDir: tmpOut,
    families: ["Calibri", "Symbol"],
    baseUrl,
  });
  assert.equal(first.families, 2);
  assert.equal(first.downloaded, 5);
  assert.equal(first.skipped, 0);
  assert.ok(existsSync(path.join(tmpOut, "celeborn-cf", "files", "CelebornCF-Regular.ttf")));
  assert.ok(existsSync(path.join(tmpOut, "noto-symbols-cf", "files", "NotoSymbolsCF-Regular.ttf")));

  // Re-running skips already-verified files on disk.
  const second = await syncFonts({
    outDir: tmpOut,
    families: ["Calibri", "Symbol"],
    baseUrl,
  });
  assert.equal(second.downloaded, 0);
  assert.equal(second.skipped, 5);

  // Verify CLI entrypoint end-to-end.
  const cliPath = path.resolve(scriptsDir, "..", "dist", "cli.js");
  const { stdout: cliOut } = await execFileAsync(
    process.execPath,
    [cliPath, "sync", "--out", tmpOut, "--families", "Arial", "--base-url", baseUrl],
    { encoding: "utf8" },
  );
  assert.match(cliOut, /Synced 1 families/);
  assert.ok(existsSync(path.join(tmpOut, "arimo-cf", "files", "ArimoCF-Regular.ttf")));
} finally {
  rmSync(tmpOut, { recursive: true, force: true });
  await new Promise((resolve) => server.close(resolve));
}

console.log(`@compatifont/fonts smoke test passed (${CATALOG.length} families, SHA-256 + sync CLI verified).`);
