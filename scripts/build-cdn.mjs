#!/usr/bin/env node
/**
 * Assembles the zero-compute static CDN tree in `dist/cdn/` from immutable git release tags
 * (`vX.Y.Z`, starting at `v0.1.0`) using `git archive`, verifying every `.ttf` SHA-256 against
 * its `compatifont.toml` manifest.
 */
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import {
  copyFileSync,
  existsSync,
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { resolveFontFile } from "./bucket-fetch.mjs";

const scriptsDir = path.dirname(fileURLToPath(import.meta.url));
const repoDir = path.resolve(scriptsDir, "..");
const outDir = path.join(repoDir, "dist", "cdn");
const CDN_ORIGIN = "https://cdn.compatifont.com";

const SEMVER_TAG_RE = /^v(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?$/;

function compareSemverTags(a, b) {
  const ma = SEMVER_TAG_RE.exec(a);
  const mb = SEMVER_TAG_RE.exec(b);
  if (!ma || !mb) {
    return a.localeCompare(b);
  }
  for (const i of [1, 2, 3]) {
    const diff = Number(ma[i]) - Number(mb[i]);
    if (diff !== 0) {
      return diff;
    }
  }
  const pa = ma[4] ?? "";
  const pb = mb[4] ?? "";
  if (pa === pb) {
    return 0;
  }
  if (pa === "") {
    return 1;
  }
  if (pb === "") {
    return -1;
  }
  return pa.localeCompare(pb);
}

function sha256Hex(buffer) {
  return createHash("sha256").update(buffer).digest("hex");
}

function readStandsInFor(fontsRoot, slug) {
  const recipePath = path.join(fontsRoot, slug, "recipe.toml");
  if (!existsSync(recipePath)) {
    return [];
  }
  const text = readFileSync(recipePath, "utf8");
  const match = /^\s*stands_in_for\s*=\s*(\[[^\]]*\])/m.exec(text);
  if (!match) {
    return [];
  }
  const parsed = JSON.parse(match[1]);
  return Array.isArray(parsed) ? parsed.filter((v) => typeof v === "string") : [];
}

function parseManifest(tomlText, slug, fontsRoot) {
  const lines = tomlText.split(/\r?\n/);
  const root = {};
  const fonts = [];
  const compatibleWith = [];
  let section = "root";
  let current = null;

  for (const raw of lines) {
    const line = raw.trim();
    if (!line || line.startsWith("#")) {
      continue;
    }
    if (line === "[[fonts]]") {
      current = {};
      fonts.push(current);
      section = "fonts";
      continue;
    }
    if (line === "[[compatible_with]]") {
      current = {};
      compatibleWith.push(current);
      section = "compatible_with";
      continue;
    }
    if (line.startsWith("[")) {
      section = "other";
      current = null;
      continue;
    }
    const eq = line.indexOf("=");
    if (eq < 0) {
      continue;
    }
    const key = line.slice(0, eq).trim();
    const val = line.slice(eq + 1).trim();
    const target = section === "root" ? root : current;
    if (!target) {
      continue;
    }
    if (val.startsWith('"') && val.endsWith('"')) {
      target[key] = JSON.parse(val);
    } else if (/^\d+$/.test(val)) {
      target[key] = Number(val);
    }
  }

  const dedupCompat = [];
  const seenCompat = new Set();
  for (const entry of compatibleWith) {
    if (!entry.family_name) {
      continue;
    }
    const ver = entry.version ?? "";
    const key = `${entry.family_name}\0${ver}`;
    if (seenCompat.has(key)) {
      continue;
    }
    seenCompat.add(key);
    dedupCompat.push({
      familyName: entry.family_name,
      version: ver,
    });
  }

  const files = fonts.map((entry) => {
    if (!entry.filename || !entry.sha256) {
      throw new Error(`Manifest ${slug}/compatifont.toml entry missing filename or sha256`);
    }
    const { filePath, bytes: buf } = resolveFontFile(
      repoDir,
      fontsRoot,
      slug,
      entry.filename,
      entry.sha256,
    );
    return {
      filename: entry.filename,
      subfamilyName: entry.subfamily_name,
      fullName: entry.full_name,
      postScriptName: entry.post_script_name,
      weight: entry.weight,
      style: entry.style,
      sha256: entry.sha256,
      bytes: buf.byteLength,
      sourcePath: filePath,
    };
  });

  const standsInFor = readStandsInFor(fontsRoot, slug);
  return {
    slug,
    familyName: root.family_name,
    version: root.version,
    spdxLicense: root.spdx_license ?? "OFL-1.1",
    files,
    compatibleWith: dedupCompat,
    ...(standsInFor.length > 0 ? { standsInFor } : {}),
  };
}

function tryFetchTags() {
  // Cloudflare Pages builds run on a shallow clone without release tags; fetch public tags best-effort.
  try {
    execFileSync("git", ["fetch", "--tags", "--quiet", "--depth=1", "origin"], {
      cwd: repoDir,
      stdio: "ignore",
    });
  } catch {
    try {
      execFileSync("git", ["fetch", "--tags", "--quiet"], {
        cwd: repoDir,
        stdio: "ignore",
      });
    } catch {
      // Offline or local-only clone: proceed with already-present tags or working-tree fallback.
    }
  }
}

function listReleaseTags() {
  tryFetchTags();
  try {
    const raw = execFileSync("git", ["tag", "--list", "v*"], {
      cwd: repoDir,
      encoding: "utf8",
    });
    return raw
      .split(/\r?\n/)
      .map((t) => t.trim())
      .filter((t) => SEMVER_TAG_RE.test(t))
      .sort(compareSemverTags);
  } catch {
    return [];
  }
}

function extractTagFonts(tag, destDir) {
  let tarBuf;
  try {
    tarBuf = execFileSync("git", ["archive", "--format=tar", tag, "--", "fonts"], {
      cwd: repoDir,
      maxBuffer: 256 * 1024 * 1024,
    });
  } catch {
    // On a shallow clone where a tag points to an unfetched commit, fetch that tag object on demand.
    execFileSync("git", ["fetch", "--quiet", "--depth=1", "origin", `refs/tags/${tag}:refs/tags/${tag}`], {
      cwd: repoDir,
      stdio: "ignore",
    });
    tarBuf = execFileSync("git", ["archive", "--format=tar", tag, "--", "fonts"], {
      cwd: repoDir,
      maxBuffer: 256 * 1024 * 1024,
    });
  }
  execFileSync("tar", ["-xf", "-", "-C", destDir], {
    input: tarBuf,
  });
}

function buildReleaseDir(tag, fontsRoot, releaseOutDir) {
  const slugs = readdirSync(fontsRoot, { withFileTypes: true })
    .filter(
      (entry) =>
        entry.isDirectory() &&
        existsSync(path.join(fontsRoot, entry.name, "compatifont.toml")),
    )
    .map((entry) => entry.name)
    .sort();

  if (slugs.length === 0) {
    throw new Error(`Release tag ${tag} contains no fonts/*/compatifont.toml entries`);
  }

  mkdirSync(releaseOutDir, { recursive: true });
  const families = [];
  const checksumEntries = [];

  for (const slug of slugs) {
    const srcFamilyDir = path.join(fontsRoot, slug);
    const dstFamilyDir = path.join(releaseOutDir, slug);
    const dstFilesDir = path.join(dstFamilyDir, "files");
    mkdirSync(dstFilesDir, { recursive: true });

    const manifestText = readFileSync(path.join(srcFamilyDir, "compatifont.toml"), "utf8");
    const family = parseManifest(manifestText, slug, fontsRoot);

    for (const file of family.files) {
      const dstFile = path.join(dstFilesDir, file.filename);
      copyFileSync(file.sourcePath, dstFile);
      checksumEntries.push(`${file.sha256}  ${slug}/files/${file.filename}`);
      delete file.sourcePath;
    }
    families.push(family);

    for (const metaName of ["OFL.txt", "compatifont.toml", "SHA256SUMS"]) {
      const srcMeta = path.join(srcFamilyDir, metaName);
      if (!existsSync(srcMeta)) {
        throw new Error(`Missing required ${metaName} in ${tag}:${slug}`);
      }
      const dstMeta = path.join(dstFamilyDir, metaName);
      copyFileSync(srcMeta, dstMeta);
      checksumEntries.push(`${sha256Hex(readFileSync(dstMeta))}  ${slug}/${metaName}`);
    }
  }

  const catalogObj = {
    format: 1,
    release: tag,
    baseUrl: `${CDN_ORIGIN}/${tag}`,
    families,
  };
  const catalogJson = JSON.stringify(catalogObj, null, 2) + "\n";
  const catalogPath = path.join(releaseOutDir, "catalog.json");
  writeFileSync(catalogPath, catalogJson, "utf8");
  checksumEntries.push(`${sha256Hex(Buffer.from(catalogJson, "utf8"))}  catalog.json`);

  checksumEntries.sort((a, b) => a.slice(66).localeCompare(b.slice(66)));
  const sumsContent = checksumEntries.join("\n") + "\n";
  writeFileSync(path.join(releaseOutDir, "SHA256SUMS"), sumsContent, "utf8");

  return { tag, families, catalogJson, sumsContent };
}

const tags = listReleaseTags();

rmSync(outDir, { recursive: true, force: true });
mkdirSync(outDir, { recursive: true });

const tmpRoot = mkdtempSync(path.join(os.tmpdir(), "compatifont-cdn-"));
let latestRelease = null;
const builtTags = [];
try {
  if (tags.length > 0) {
    for (const tag of tags) {
      const tagExtractDir = path.join(tmpRoot, tag);
      mkdirSync(tagExtractDir, { recursive: true });
      extractTagFonts(tag, tagExtractDir);
      const fontsRoot = path.join(tagExtractDir, "fonts");
      const built = buildReleaseDir(tag, fontsRoot, path.join(outDir, tag));
      latestRelease = built;
      builtTags.push(tag);
      const faceCount = built.families.reduce((sum, f) => sum + f.files.length, 0);
      console.log(`Built CDN release ${tag}: ${built.families.length} families, ${faceCount} verified .ttf faces`);
    }
  } else {
    const fallbackTag = "v0.1.0";
    const built = buildReleaseDir(fallbackTag, path.join(repoDir, "fonts"), path.join(outDir, fallbackTag));
    latestRelease = built;
    builtTags.push(fallbackTag);
    const faceCount = built.families.reduce((sum, f) => sum + f.files.length, 0);
    console.log(`Built CDN release ${fallbackTag} from working tree: ${built.families.length} families, ${faceCount} verified .ttf faces`);
  }
} finally {
  rmSync(tmpRoot, { recursive: true, force: true });
}

// Emit /latest/ pointing to the highest semver release, plus Cloudflare Pages `_redirects`
// so `/latest/<slug>/files/<File>.ttf` and manifests always serve the latest release with no
// version number required in landing-page links.
const latestDir = path.join(outDir, "latest");
mkdirSync(latestDir, { recursive: true });
writeFileSync(path.join(latestDir, "catalog.json"), latestRelease.catalogJson, "utf8");
writeFileSync(path.join(latestDir, "SHA256SUMS"), latestRelease.sumsContent, "utf8");
writeFileSync(path.join(outDir, "_redirects"), `/latest/* /${latestRelease.tag}/:splat 200\n`, "utf8");

// Static Cloudflare Pages headers — zero Workers required.
// Cloudflare Pages `_headers` supports a single trailing splat per path, so emit one rule per tag.
const versionHeaderBlocks = builtTags.flatMap((tag) => [
  `/${tag}/*`,
  "  Cache-Control: public, max-age=31536000, immutable",
  "",
]);
const headers = [
  "/*",
  "  Access-Control-Allow-Origin: *",
  "  Cross-Origin-Resource-Policy: cross-origin",
  "  X-Content-Type-Options: nosniff",
  "",
  ...versionHeaderBlocks,
  "/latest/*",
  "  Cache-Control: public, max-age=300",
  "",
].join("\n");
writeFileSync(path.join(outDir, "_headers"), headers, "utf8");

console.log(`CDN build complete in ${outDir} (releases: ${builtTags.join(", ")}, latest: ${latestRelease.tag}).`);
