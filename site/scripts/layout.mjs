// @ts-check
/**
 * The parts that every page shares: the head with the page's own fonts, the running head with
 * the wordmark, the sections set on the grid, code with a copy button, and the colophon.
 */
import { readFileSync } from "node:fs";
import { CDN, REPOSITORY } from "./catalog.mjs";
import { Html, html } from "./html.mjs";

export const SITE = "https://compatifont.com";

/**
 * The faces that set the page itself, by the slug of their font: Arimo CF for the text and
 * Curunír CF for the code. Their fallbacks in styles.css have the same widths.
 *
 * Each page preloads only Arimo CF Regular as a compact Latin-subset WOFF2 (~59 KB instead of
 * two full 1.6 MB TTFs). The full CDN TTF stays declared as a fallback for glyphs outside the
 * subset.
 */
const UI_SUBSET_RANGE =
  "U+0020-007E, U+00A0-017F, U+2000-206F, U+2190-21FF, U+2212, U+2264-2265, U+25CB, U+25CF, U+2713, U+2717";

const PAGE_FONTS = [
  {
    family: "Arimo CF",
    slug: "arimo-cf",
    preload: ["ArimoCF-Regular.woff2"],
    woff2: new Set([
      "ArimoCF-Regular.ttf",
      "ArimoCF-Bold.ttf",
      "ArimoCF-Italic.ttf",
      "ArimoCF-BoldItalic.ttf",
    ]),
  },
  {
    family: "Curunír CF",
    slug: "curunir-cf",
    preload: [],
    woff2: new Set(["CurunirCF-Regular.ttf", "CurunirCF-Bold.ttf"]),
  },
];

/**
 * The wordmark, read from public/wordmark.svg and set inline so that it takes the text color.
 * @param {string} siteDir
 */
export function readWordmark(siteDir) {
  const svg = readFileSync(`${siteDir}/public/wordmark.svg`, "utf8");
  const viewBox = /viewBox="([^"]+)"/.exec(svg)?.[1];
  const d = / d="([^"]+)"/.exec(svg)?.[1];
  if (!viewBox || !d) {
    throw new Error("public/wordmark.svg needs a viewBox and one path");
  }
  return new Html(
    `<svg class="wordmark" viewBox="${viewBox}" role="img" aria-label="Compatifont"><path fill="currentColor" d="${d}"/></svg>`,
  );
}

/**
 * @param {readonly import("./catalog.mjs").Font[]} fonts
 */
function fontFaces(fonts) {
  const rules = PAGE_FONTS.flatMap(({ family, slug, woff2 }) => {
    const font = fonts.find((candidate) => candidate.slug === slug);
    if (!font) {
      throw new Error(`the page font ${slug} is not in the catalog`);
    }
    return font.faces.flatMap((face) => {
      const cdnRule =
        `@font-face{font-family:"${family}";src:url("${face.url}") format("truetype");` +
        `font-weight:${face.weight};font-style:${face.style};font-display:swap}`;
      if (!woff2.has(face.filename)) {
        return [cdnRule];
      }
      const woff2File = face.filename.replace(/\.ttf$/i, ".woff2");
      const subsetRule =
        `@font-face{font-family:"${family}";src:url("/fonts/ui/${woff2File}") format("woff2");` +
        `font-weight:${face.weight};font-style:${face.style};font-display:swap;unicode-range:${UI_SUBSET_RANGE}}`;
      return [cdnRule, subsetRule];
    });
  });
  const preloads = PAGE_FONTS.flatMap(({ preload }) =>
    preload.map(
      (file) =>
        html`<link rel="preload" href="${`/fonts/ui/${file}`}" as="font" type="font/woff2" crossorigin />`,
    ),
  );
  return html`${preloads}
    <style>
      ${new Html(rules.join("\n"))}
    </style>`;
}

const NAVIGATION = [
  ["Fonts", "/#fonts"],
  ["Comparison", "/#comparison"],
  ["Installation", "/#installation"],
  ["Format", "/#format"],
  ["GitHub", REPOSITORY],
];

/**
 * @typedef {object} Page
 * @property {string} title
 * @property {string} description
 * @property {string} [path] the page's canonical path on the site, such as "/fonts/arimo-cf"; omitted on error pages
 * @property {string} [script] the page's module, such as "/src/home.ts"
 * @property {Html} body
 * @property {Html} wordmark
 * @property {readonly import("./catalog.mjs").Font[]} fonts
 * @property {string} [bodyAttributes]
 * @property {string} [robots] optional robots directive such as "noindex"
 * @property {object} [jsonLd] optional Schema.org JSON-LD payload
 */

/** Safely serialize JSON-LD for embedding inside a `<script>` tag. */
function jsonLdTag(/** @type {object | undefined} */ data) {
  if (!data) {
    return "";
  }
  const safe = JSON.stringify(data).replace(/</g, "\\u003c");
  return html`    <script type="application/ld+json">${new Html(safe)}</script>\n`;
}

/** @param {Page} page */
export function document(page) {
  const canonicalUrl = page.path ? SITE + page.path : null;
  return html`<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>${page.title}</title>
    <meta name="description" content="${page.description}" />
${page.robots ? html`    <meta name="robots" content="${page.robots}" />\n` : ""}${canonicalUrl ? html`    <link rel="canonical" href="${canonicalUrl}" />\n` : ""}    <link rel="icon" href="/favicon.ico" sizes="any" />
    <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
    <meta property="og:site_name" content="Compatifont" />
    <meta property="og:type" content="website" />
    <meta property="og:title" content="${page.title}" />
    <meta property="og:description" content="${page.description}" />
${canonicalUrl ? html`    <meta property="og:url" content="${canonicalUrl}" />\n` : ""}    <meta property="og:image" content="${`${SITE}/og.png`}" />
    <meta property="og:image:alt" content="Compatifont specimen showing metric-compatible open replacements for Windows and Office fonts" />
    <meta name="twitter:card" content="summary_large_image" />
    <meta name="twitter:title" content="${page.title}" />
    <meta name="twitter:description" content="${page.description}" />
    <meta name="twitter:image" content="${`${SITE}/og.png`}" />
${jsonLdTag(page.jsonLd)}    <link rel="preconnect" href="https://cdn.compatifont.com" crossorigin />
    ${fontFaces(page.fonts)}
    <link rel="stylesheet" href="/src/styles.css" />
  </head>
  <body${new Html(page.bodyAttributes ?? "")}>
    <a class="skip" href="#main">Skip to the content</a>
    <header class="sheet running-head">
      <a class="home" href="/">${page.wordmark}</a>
      <nav aria-label="Site">
        <ul>
          ${NAVIGATION.map(([label, href]) => html`<li><a href="${href}">${label}</a></li>`)}
        </ul>
      </nav>
    </header>
    <main id="main" class="sheet">
      ${page.body}
    </main>
    ${colophon()}
${page.script ? html`    <script type="module" src="${page.script}"></script>\n` : ""}  </body>
</html>
`;
}

/**
 * One section of a page: its title in the left column, its content beside it.
 * @param {{ id: string, title: string, body: Html, className?: string }} part
 */
export function part({ id, title, body, className = "" }) {
  return html`<section class="${`part ${className}`.trim()}" id="${id}" aria-labelledby="${`${id}-title`}">
    <h2 class="part-title" id="${`${id}-title`}">${title}</h2>
    ${body}
  </section>`;
}

/**
 * Code set apart under a line that names its language, with a button that copies it.
 * @param {"Shell" | "CSS" | "JavaScript" | "TOML"} language
 * @param {string} label what the code is, for the button's accessible name
 * @param {string} code
 */
export function code(language, label, code) {
  return html`<div class="code">
    <div class="code-head">
      <span>${language}</span>
      <button type="button" class="copy" data-copy aria-label="${`Copy ${label}`}">Copy</button>
    </div>
    <pre><code>${code}</code></pre>
  </div>`;
}

function colophon() {
  return html`<footer class="sheet colophon" aria-labelledby="colophon-title">
    <h2 class="part-title" id="colophon-title">Colophon</h2>
    <div class="colophon-body">
      <p>
        This page is set in Arimo CF, and its code in Curunír CF, both loaded from
        <a href="${CDN}/catalog.json">cdn.compatifont.com</a>. Until they arrive, your browser draws
        Arial and Courier New if it has them. Those have the same widths, so no line moves when the
        fonts load. The name at the top is Yodel Grotesk Black, drawn as outlines.
      </p>
      <p>
        The code of Compatifont is under the MIT license, and the fonts are under the SIL Open Font
        License 1.1. Their bases keep their own licenses, which the repository keeps in
        <a href="${`${REPOSITORY}/tree/main/bases`}"><code>bases/</code></a>.
      </p>
      <ul class="colophon-links">
        <li><a href="https://f-office.org">F-Office</a></li>
        <li><a href="${REPOSITORY}">Source code</a></li>
        <li><a href="${`${REPOSITORY}/releases`}">Releases</a></li>
        <li><a href="https://www.npmjs.com/package/@compatifont/fonts">npm package</a></li>
        <li><a href="https://crates.io/crates/compatifont-fonts">Rust crates</a></li>
        <li><a href="${`${REPOSITORY}/blob/main/docs/SPEC.md`}">Specification</a></li>
      </ul>
    </div>
  </footer>`;
}
