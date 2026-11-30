#!/usr/bin/env node
/**
 * Generates Compatifont site data (`site/src/data.generated.ts`), copies cover assets into
 * `site/public/`, and pre-renders static per-family pages (`site/fonts/<slug>/index.html`) from
 * the repository's `fonts/` metadata.
 */
import { createHash } from "node:crypto";
import {
  copyFileSync,
  existsSync,
  mkdirSync,
  readdirSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const scriptsDir = path.dirname(fileURLToPath(import.meta.url));
const siteDir = path.resolve(scriptsDir, "..");
const repoDir = path.resolve(siteDir, "..");
const fontsRoot = path.join(repoDir, "fonts");
const publicDir = path.join(siteDir, "public");
const coversOutDir = path.join(publicDir, "covers");
const fontPagesRoot = path.join(siteDir, "fonts");

const RELEASE_TAG = "v0.1.0";
const CDN_BASE_URL = `https://cdn.compatifont.com/${RELEASE_TAG}`;
const RAW_FALLBACK_BASE_URL = `https://raw.githubusercontent.com/osolmaz/compatifont/${RELEASE_TAG}/fonts`;

const SYMBOL_TARGETS = [
  "Symbol",
  "Wingdings",
  "Wingdings 2",
  "Wingdings 3",
  "Webdings",
];

function escapeHtml(text) {
  return String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function formatBytes(bytes) {
  if (bytes >= 1024 * 1024) {
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }
  return `${Math.round(bytes / 1024)} KB`;
}

function parseCheckFile(checkPath) {
  if (!existsSync(checkPath)) {
    return null;
  }
  const text = readFileSync(checkPath, "utf8");
  let section = "";
  let compared = null;
  let differing = null;
  const scripts = [];
  let equalItems = 0;
  let totalItems = 0;

  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith("#")) {
      continue;
    }
    if (line.startsWith("[")) {
      section = line;
      continue;
    }
    const eq = line.indexOf("=");
    if (eq < 0) {
      continue;
    }
    const key = line.slice(0, eq).trim().replace(/^"|"$/g, "");
    const val = line.slice(eq + 1).trim();

    if (section === '[items."hmtx.advanceWidth"]') {
      if (key === "compared" && /^\d+$/.test(val)) {
        compared = Number(val);
      } else if (key === "differing" && /^\d+$/.test(val)) {
        differing = Number(val);
      }
    } else if (section === '[items."hmtx.advanceWidth".scripts]') {
      if (val === '"equal"') {
        scripts.push(key);
      }
    } else if (section.startsWith("[items.") && !section.includes(".scripts]")) {
      if (key === "result") {
        totalItems += 1;
        if (val === '"equal"') {
          equalItems += 1;
        }
      }
    }
  }
  return { compared, differing, scripts: scripts.sort(), equalItems, totalItems };
}

function parseManifest(tomlText, slug) {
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
      current = { items: {} };
      compatibleWith.push(current);
      section = "compatible_with";
      continue;
    }
    if (line === "[compatible_with.items]") {
      section = "compatible_items";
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
    const key = line.slice(0, eq).trim().replace(/^"|"$/g, "");
    const val = line.slice(eq + 1).trim();

    if (section === "compatible_items" && current) {
      current.items[key] = val.startsWith('"') && val.endsWith('"') ? JSON.parse(val) : val;
      continue;
    }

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

  const faces = fonts.map((entry) => {
    const filePath = path.join(fontsRoot, slug, "files", entry.filename);
    const buf = readFileSync(filePath);
    const actualSha = createHash("sha256").update(buf).digest("hex");
    if (entry.sha256 && entry.sha256 !== actualSha) {
      throw new Error(`SHA-256 mismatch for ${slug}/${entry.filename}`);
    }
    return {
      filename: entry.filename,
      subfamilyName: entry.subfamily_name,
      fullName: entry.full_name,
      postScriptName: entry.post_script_name,
      weight: entry.weight,
      style: entry.style,
      sha256: actualSha,
      bytes: buf.byteLength,
    };
  });

  // Deduplicate compatible_with by (family_name, version), preferring full-font (no script restriction) entries.
  const targetMap = new Map();
  for (const entry of compatibleWith) {
    if (!entry.family_name) {
      continue;
    }
    const ver = entry.version ?? "";
    const key = `${entry.family_name}\0${ver}`;
    const existing = targetMap.get(key);
    const hasScriptsFilter = Boolean(entry.scripts);
    if (!existing || (existing.hasScriptsFilter && !hasScriptsFilter)) {
      const checkInfo = entry.reference
        ? parseCheckFile(path.join(repoDir, entry.reference))
        : null;
      const items = entry.items ?? {};
      const layoutKeys = [
        "hmtx.advanceWidth",
        "hhea.ascender",
        "hhea.descender",
        "OS/2.sTypoAscender",
        "OS/2.sTypoDescender",
        "OS/2.usWinAscent",
        "OS/2.usWinDescent",
      ];
      const allLayoutEqual = layoutKeys.every((k) => items[k] === "equal");
      const level = allLayoutEqual
        ? "layout"
        : items["hmtx.advanceWidth"] === "equal"
          ? "widths"
          : "measured";
      targetMap.set(key, {
        familyName: entry.family_name,
        version: ver,
        basis: entry.basis ?? "check",
        reference: entry.reference ?? "",
        level,
        compared: checkInfo?.compared ?? null,
        differing: checkInfo?.differing ?? null,
        scripts: checkInfo?.scripts ?? [],
        equalItems: checkInfo?.equalItems ?? 0,
        totalItems: checkInfo?.totalItems ?? 0,
        hasScriptsFilter,
      });
    }
  }

  const targets = [...targetMap.values()].map(({ hasScriptsFilter: _unused, ...rest }) => rest);
  const oflText = readFileSync(path.join(fontsRoot, slug, "OFL.txt"), "utf8").trim();
  const totalBytes = faces.reduce((sum, f) => sum + f.bytes, 0);

  return {
    slug,
    familyName: root.family_name,
    version: root.version,
    spdxLicense: root.spdx_license ?? "OFL-1.1",
    faces,
    totalBytes,
    targets,
    symbolTargets: slug === "noto-symbols-cf" ? SYMBOL_TARGETS : [],
    oflText,
  };
}

function renderFamilyHtml(family) {
  const replacesLabel =
    family.targets.length > 0
      ? [...new Set(family.targets.map((t) => t.familyName))].join(", ")
      : family.symbolTargets.join(", ");

  const targetRows =
    family.targets.length > 0
      ? family.targets
          .map((t) => {
            const widthBadge =
              t.compared !== null && t.differing === 0
                ? `Equal in all ${t.compared.toLocaleString("en-US")} places`
                : t.compared !== null
                  ? `${t.differing} differing of ${t.compared.toLocaleString("en-US")}`
                  : "Verified";
            const scriptsHtml =
              t.scripts.length > 0
                ? `<div class="tag-row">${t.scripts.map((s) => `<span class="tag">${escapeHtml(s)}</span>`).join("")}</div>`
                : "";
            return `<tr>
              <td><strong>${escapeHtml(t.familyName)}</strong> <span class="muted">${escapeHtml(t.version)}</span></td>
              <td><span class="badge badge-${escapeHtml(t.level)}">${escapeHtml(t.level)}</span></td>
              <td>${escapeHtml(widthBadge)}${scriptsHtml}</td>
              <td>${t.totalItems > 0 ? `${t.equalItems} / ${t.totalItems} items equal` : escapeHtml(t.basis)}</td>
            </tr>`;
          })
          .join("\n")
      : `<tr>
          <td><strong>${escapeHtml(family.symbolTargets.join(", "))}</strong></td>
          <td><span class="badge badge-map">symbol map</span></td>
          <td>Mapped at Unicode code points for drop-in symbol substitution</td>
          <td>Character map</td>
        </tr>`;

  const faceRows = family.faces
    .map((face) => {
      const cdnHref = `${CDN_BASE_URL}/${family.slug}/files/${face.filename}`;
      return `<tr>
        <td><a class="file-link" href="${escapeHtml(cdnHref)}" download>${escapeHtml(face.filename)}</a></td>
        <td>${escapeHtml(face.subfamilyName)}</td>
        <td>${face.weight} / ${escapeHtml(face.style)}</td>
        <td>${escapeHtml(formatBytes(face.bytes))}</td>
        <td><code class="sha">${escapeHtml(face.sha256)}</code></td>
      </tr>`;
    })
    .join("\n");

  const faceOptions = family.faces
    .map(
      (face, idx) =>
        `<option value="${idx}">${escapeHtml(face.subfamilyName)} (${face.weight}${face.style === "italic" ? " italic" : ""})</option>`,
    )
    .join("\n");

  const crateFeature = family.slug;
  const crateName = `compatifont-${family.slug}`;

  return `<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <meta
      name="description"
      content="${escapeHtml(family.familyName)} (${escapeHtml(family.spdxLicense)}) — metric-compatible open drop-in replacement for ${escapeHtml(replacesLabel)}."
    />
    <title>${escapeHtml(family.familyName)} — Compatifont</title>
    <script>
      try {
        const t = localStorage.getItem("compatifont:theme");
        if (t === "light" || t === "dark") document.documentElement.dataset.theme = t;
      } catch {}
    </script>
    <link rel="stylesheet" href="/src/styles.css" />
  </head>
  <body data-family-slug="${escapeHtml(family.slug)}">
    <header class="topbar">
      <div class="container topbar-inner">
        <a class="brand" href="/">
          <span class="brand-mark" aria-hidden="true">Cf</span>
          <span class="brand-name">Compatifont</span>
        </a>
        <nav class="topnav" aria-label="Primary">
          <a href="/#tester">Tester</a>
          <a href="/#compatibility">Compatibility</a>
          <a href="/#install">Install</a>
          <a href="/#families">All 13 families</a>
          <a href="https://github.com/osolmaz/compatifont" rel="noreferrer">GitHub</a>
        </nav>
        <button id="theme-toggle" type="button" class="icon-btn" aria-label="Toggle color theme" title="Toggle color theme">Theme</button>
      </div>
    </header>

    <main class="container page-main">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="/">Compatifont</a>
        <span aria-hidden="true">/</span>
        <a href="/#families">Families</a>
        <span aria-hidden="true">/</span>
        <span>${escapeHtml(family.familyName)}</span>
      </nav>

      <section class="family-hero">
        <div>
          <p class="eyebrow">${escapeHtml(family.spdxLicense)} · v${escapeHtml(family.version)} · ${family.faces.length} ${family.faces.length === 1 ? "face" : "faces"} (${escapeHtml(formatBytes(family.totalBytes))})</p>
          <h1>${escapeHtml(family.familyName)}</h1>
          <p class="lead">Open drop-in replacement tracking the layout of <strong>${escapeHtml(replacesLabel)}</strong>.</p>
          <div class="hero-actions">
            <a class="btn btn-primary" href="#faces">Download .ttf faces</a>
            <a class="btn btn-secondary" href="${escapeHtml(`${CDN_BASE_URL}/${family.slug}/compatifont.toml`)}">compatifont.toml</a>
            <a class="btn btn-secondary" href="${escapeHtml(`${CDN_BASE_URL}/${family.slug}/SHA256SUMS`)}">SHA256SUMS</a>
          </div>
        </div>
        <figure class="cover-frame">
          <img src="/covers/${escapeHtml(family.slug)}.svg" alt="${escapeHtml(family.familyName)} specimen cover" />
        </figure>
      </section>

      <section class="section card" id="family-tester">
        <div class="section-head">
          <h2>Live browser preview</h2>
          <span id="face-status" class="status-pill">Loading face…</span>
        </div>
        <div class="tester-controls">
          <label class="control">
            <span>Face</span>
            <select id="family-face-select">
              ${faceOptions}
            </select>
          </label>
          <label class="control">
            <span>Size <output id="family-size-out">32px</output></span>
            <input id="family-size" type="range" min="14" max="72" value="32" />
          </label>
        </div>
        <div
          id="family-specimen"
          class="specimen-box"
          contenteditable="true"
          spellcheck="false"
          aria-label="Editable font specimen"
        >The quick brown fox jumps over the lazy dog. 0123456789 — Metric-compatible layout without proprietary font files.</div>
      </section>

      <section class="section" id="targets">
        <h2>Measured compatibility</h2>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Matched family</th>
                <th>Level</th>
                <th>Measured advance widths</th>
                <th>Summary</th>
              </tr>
            </thead>
            <tbody>
              ${targetRows}
            </tbody>
          </table>
        </div>
      </section>

      <section class="section" id="faces">
        <h2>Faces &amp; SHA-256 digests</h2>
        <p class="muted">Served immutably from <code>${escapeHtml(`${CDN_BASE_URL}/${family.slug}/files/`)}</code> with CORS enabled and 1-year immutable caching.</p>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>File</th>
                <th>Subfamily</th>
                <th>Weight / Style</th>
                <th>Size</th>
                <th>SHA-256</th>
              </tr>
            </thead>
            <tbody>
              ${faceRows}
            </tbody>
          </table>
        </div>
      </section>

      <section class="section" id="use">
        <h2>Use ${escapeHtml(family.familyName)}</h2>
        <div class="two-col">
          <div class="card">
            <h3>JavaScript / TypeScript</h3>
            <pre><code>npm install @compatifont/fonts
# Or mirror only this family into public/fonts:
npx @compatifont/fonts sync --out public/fonts --families ${escapeHtml(family.slug)}</code></pre>
          </div>
          <div class="card">
            <h3>Rust</h3>
            <pre><code>cargo add compatifont-fonts --features ${escapeHtml(crateFeature)}
# Or directly:
cargo add ${escapeHtml(crateName)} --features files</code></pre>
          </div>
        </div>
      </section>

      <section class="section" id="license">
        <h2>License (${escapeHtml(family.spdxLicense)})</h2>
        <details class="license-box" open>
          <summary>SIL Open Font License 1.1 (OFL.txt)</summary>
          <pre class="license-text">${escapeHtml(family.oflText)}</pre>
        </details>
      </section>
    </main>

    <footer class="footer">
      <div class="container footer-inner">
        <span>Compatifont — open metric-compatible fonts (OFL-1.1) and toolkit (MIT).</span>
        <nav class="footer-links">
          <a href="/">Home</a>
          <a href="https://github.com/osolmaz/compatifont" rel="noreferrer">GitHub</a>
          <a href="https://f-office.org" rel="noreferrer">F-Office</a>
        </nav>
      </div>
    </footer>

    <script type="module" src="/src/family.ts"></script>
  </body>
</html>
`;
}

mkdirSync(coversOutDir, { recursive: true });
copyFileSync(path.join(repoDir, "docs", "cover.png"), path.join(publicDir, "cover.png"));

const slugs = readdirSync(fontsRoot, { withFileTypes: true })
  .filter(
    (entry) =>
      entry.isDirectory() &&
      existsSync(path.join(fontsRoot, entry.name, "compatifont.toml")),
  )
  .map((entry) => entry.name)
  .sort();

const families = slugs.map((slug) => {
  const manifest = readFileSync(path.join(fontsRoot, slug, "compatifont.toml"), "utf8");
  const coverSrc = path.join(fontsRoot, slug, "cover.svg");
  if (existsSync(coverSrc)) {
    copyFileSync(coverSrc, path.join(coversOutDir, `${slug}.svg`));
  }
  return parseManifest(manifest, slug);
});

rmSync(fontPagesRoot, { recursive: true, force: true });
for (const family of families) {
  const dir = path.join(fontPagesRoot, family.slug);
  mkdirSync(dir, { recursive: true });
  writeFileSync(path.join(dir, "index.html"), renderFamilyHtml(family), "utf8");
}

const tsFamilies = families.map(({ oflText: _ofl, ...summary }) => summary);
const dataTs = `// Generated by site/scripts/generate.mjs from fonts/*/compatifont.toml and checks/*.toml.
export interface SiteFace {
  readonly filename: string;
  readonly subfamilyName: string;
  readonly fullName: string;
  readonly postScriptName: string;
  readonly weight: number;
  readonly style: string;
  readonly sha256: string;
  readonly bytes: number;
}

export interface SiteTarget {
  readonly familyName: string;
  readonly version: string;
  readonly basis: string;
  readonly reference: string;
  readonly level: string;
  readonly compared: number | null;
  readonly differing: number | null;
  readonly scripts: readonly string[];
  readonly equalItems: number;
  readonly totalItems: number;
}

export interface SiteFamily {
  readonly slug: string;
  readonly familyName: string;
  readonly version: string;
  readonly spdxLicense: string;
  readonly faces: readonly SiteFace[];
  readonly totalBytes: number;
  readonly targets: readonly SiteTarget[];
  readonly symbolTargets: readonly string[];
}

export const RELEASE_TAG = ${JSON.stringify(RELEASE_TAG)} as const;
export const CDN_BASE_URL = ${JSON.stringify(CDN_BASE_URL)} as const;
export const RAW_FALLBACK_BASE_URL = ${JSON.stringify(RAW_FALLBACK_BASE_URL)} as const;

export const FAMILIES: readonly SiteFamily[] = ${JSON.stringify(tsFamilies, null, 2)} as const;
`;

mkdirSync(path.join(siteDir, "src"), { recursive: true });
writeFileSync(path.join(siteDir, "src", "data.generated.ts"), dataTs, "utf8");
console.log(`Generated Compatifont site metadata and ${families.length} static family pages.`);
