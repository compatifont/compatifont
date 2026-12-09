// @ts-check
/** The page of one font: its specimen, its characters, what its checks measured, its files. */
import { CDN, REPOSITORY, mainEntry, measuredWidths, scriptName } from "./catalog.mjs";
import { familyLabel, html, list, size } from "./html.mjs";
import { SITE, code, document, part } from "./layout.mjs";
import { GROUPS, groupSummary } from "./levels.mjs";

/**
 * @typedef {import("./catalog.mjs").Font} Font
 * @typedef {import("./catalog.mjs").Entry} Entry
 */

/** The sizes of the specimen, in CSS pixels. */
const SPECIMEN_SIZES = [72, 48, 36, 24, 18, 14, 12];
const SPECIMEN_TEXT = "Sphinx of black quartz, judge my vow";

/** Default waterfall specimen text for East Asian fonts by regional slug suffix. */
function defaultSpecimenText(/** @type {Font} */ font) {
  if (!font.replaces) {
    return font.outline.symbols(SYMBOL_COUNT).join(" ");
  }
  if (font.slug.endsWith("-jp-cf")) {
    return "すべての人間は、生れながらにして自由であり、平等である。";
  }
  if (font.slug.endsWith("-sc-cf")) {
    return "人人生而自由，在尊严和权利上一律平等。";
  }
  if (font.slug.endsWith("-tc-cf")) {
    return "人人生而自由，在尊嚴和權利上一律平等。";
  }
  if (font.slug === "plumeria-cf") {
    return "มนุษย์ทั้งปวงเกิดมามีอิสระและเสมอภาคกันในศักดิ์ศรีและสิทธิ";
  }
  if (font.slug.endsWith("-kr-cf")) {
    return "모든 인간은 태어날 때부터 자유로우며 동등하다.";
  }
  return SPECIMEN_TEXT;
}

/** The lines of the character plate; a font shows each line whose characters it mostly maps. */
const PLATE_LINES = [
  ["Capitals", "ABCDEFGHIJKLMNOPQRSTUVWXYZ"],
  ["Small letters", "abcdefghijklmnopqrstuvwxyz"],
  ["Figures", "0123456789"],
  ["Signs", "&!?.,:;()[]{}/@#%*+=<>€$£¥§¶†©"],
  ["Accented Latin", "ÀÁÂÄÅÆÇÉÈÊËÍÎÏÑÓÔÖØŒÚÛÜŸ"],
  ["", "àáâäåæçéèêëíîïñóôöøœúûüÿß"],
  ["Greek", "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ"],
  ["", "αβγδεζηθικλμνξοπρστυφχψω"],
  ["Cyrillic", "АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"],
  ["", "абвгдежзийклмнопрстуфхцчшщъыьэюя"],
  ["Hebrew", "אבגדהוזחטיכלמנסעפצקרשת"],
  ["Arabic", "أبجد هوز حطي كلمن سعفص قرشت"],
  ["Japanese", "あいうえおかきくけこアイウエオ漢字"],
  ["Chinese", "人人生而自由在尊严和权利上一律平等"],
  ["Korean", "가나다라마바사아자차카타파하모든인간"],
  ["Math", "∑∏∫∮√∞∂∇±×÷≤≥≠≈≡∈∉⊂⊃∪∩→⇒↔∀∃"],
];
const SYMBOL_ROWS = 6;
const SYMBOL_COUNT = 16;

/** The matched font's family for the fallback of the specimen, quoted for CSS. */
function fallbackStack(/** @type {Font} */ font) {
  const family = font.replaces ?? "Noto Sans Symbols 2";
  return `"${family}", sans-serif`;
}

function header(/** @type {Font} */ font, /** @type {number} */ total) {
  const main = mainEntry(font);
  const styles = list(font.faces.map((face) => face.subfamilyName));
  const lead = font.replaces
    ? html`${familyLabel(font.familyName)} is a Compatifont open font that tracks the layout of ${font.replaces}.`
    : html`${familyLabel(font.familyName)} is a Compatifont open font for the symbols of ${list(font.standsInFor)}.`;
  const measured = main?.check
    ? html`<p>
        Its letters are drawn from ${font.base} and the other fonts under
        <a href="#credits">Credits</a>. Its check against ${main.familyName} ${main.check.matchedVersion}
        found advance widths ${measuredWidths(main.check)}, in ${styles}.
      </p>`
    : html`<p>
        It is drawn from ${list(font.base.split(", "))}. A document that sets a character in one of
        those symbol fonts gives a code of the font, and a program that maps the code to its
        Unicode character can draw the symbol with ${font.familyName}. It shares no widths with
        the symbol fonts, so such a program lays out each symbol with the symbol font’s own width.
      </p>`;
  const headingText = font.replaces
    ? `${font.familyName}: open replacement for ${font.replaces}`
    : `${font.familyName}: open replacement for ${list(font.standsInFor)}`;
  return html`<section class="font-head" aria-labelledby="page-title">
    <nav class="font-place breadcrumb" aria-label="Breadcrumb">
      <ol>
        <li><a href="/">Compatifont</a></li>
        <li><a href="/#fonts">Fonts</a></li>
        <li aria-current="page">${font.familyName}</li>
      </ol>
      <span class="font-count">${font.number} of ${total}</span>
    </nav>
    <h1 class="font-name" id="page-title">
      ${font.nameOutline.svg(font.familyName)}<span class="visually-hidden">${headingText}</span>
    </h1>
    <p class="lead">${lead}</p>
    <div class="opening-body">
      ${measured}
      <p class="actions">
        <a href="#files">Download ${font.familyName} (.ttf)</a>
        <a href="${font.folderUrl}" target="_blank" rel="noopener noreferrer">GitHub</a>
      </p>
    </div>
  </section>`;
}

function specimen(/** @type {Font} */ font) {
  const text = defaultSpecimenText(font);
  return html`<div class="part-body specimen-controls">
      <fieldset class="styles">
        <legend>Style</legend>
        ${font.faces.map(
          (face, index) => html`<label>
            <input type="radio" name="style" value="${index}" ${index === 0 ? html`checked` : ""} />
            ${face.subfamilyName}
          </label>`,
        )}
      </fieldset>
      <label class="text-field">
        <span>Text</span>
        <input type="text" value="${text}" data-specimen-text spellcheck="false" />
      </label>
    </div>
    <div class="waterfall wide" data-specimen style="${`font-family: ${fallbackStack(font)}`}">
      ${SPECIMEN_SIZES.map(
        (pixels) => html`<div class="waterfall-line">
          <span class="waterfall-size">${pixels} px</span>
          <p style="${`font-size: ${pixels}px`}">${text}</p>
        </div>`,
      )}
    </div>`;
}

function characters(/** @type {Font} */ font) {
  if (!font.replaces) {
    const symbols = font.outline.symbols(SYMBOL_ROWS * SYMBOL_COUNT);
    const rows = Array.from({ length: SYMBOL_ROWS }, (_, row) =>
      symbols.slice(row * SYMBOL_COUNT, (row + 1) * SYMBOL_COUNT).join(" "),
    ).filter(Boolean);
    return html`<div class="part-body">
        <p>A sample of its signs, taken at even steps through its characters and drawn from the font file at build time.</p>
      </div>
      <div class="plate-lines wide">
      ${rows.map((row) => html`<div class="plate-line"><span class="plate-glyphs">${font.outline.svg(row, "outline")}</span></div>`)}
    </div>`;
  }
  const lines = PLATE_LINES.map(([label = "", text = ""]) => [label, font.outline.mapped(text), text]).filter(
    ([, mapped = "", text = ""]) => mapped.replaceAll(" ", "").length * 2 > text.replaceAll(" ", "").length,
  );
  return html`<div class="part-body">
      <p>Drawn from the font file at build time, so each letter is ${font.familyName}’s own.</p>
    </div>
    <div class="plate-lines wide">
      ${lines.map(
        ([label = "", mapped = ""]) => html`<div class="plate-line">
          <span class="plate-label">${label}</span>
          <span class="plate-glyphs">${font.outline.svg(mapped, "outline")}<span class="visually-hidden">${mapped}</span></span>
        </div>`,
      )}
    </div>`;
}

/** The heading of one entry's column: the matched font, its version and its characters. */
function entryHead(/** @type {Entry} */ entry) {
  const only = entry.check?.matchedSubfamilies.length === 1 ? `, ${entry.check.matchedSubfamilies[0]} only` : "";
  const scope = entry.scripts ? list(entry.scripts.map(scriptName)) : "all characters";
  return html`${entry.familyName} ${entry.version ?? ""}<span class="column-note">${scope}${only}</span>`;
}

function results(/** @type {Font} */ font) {
  const entries = font.entries;
  return html`<div class="part-body">
      <p>
        Each column is one check of ${font.familyName} against ${font.replaces}. A group is equal
        when each of its items is equal. The
        <a href="${`${REPOSITORY}/blob/main/docs/SPEC.md`}">specification</a> says what each item
        compares.
      </p>
    </div>
    <div class="table-wrap wide">
      <table class="results">
        <thead>
          <tr>
            <th scope="col">Group</th>
            ${entries.map((entry) => html`<th scope="col">${entryHead(entry)}</th>`)}
          </tr>
        </thead>
        <tbody>
          <tr class="row-level">
            <th scope="row">Level</th>
            ${entries.map((entry) => html`<td>${entry.level ?? "none"}</td>`)}
          </tr>
          <tr>
            <th scope="row">Advance widths</th>
            ${entries.map((entry) => html`<td>${entry.check ? measuredWidths(entry.check) : ""}</td>`)}
          </tr>
          ${GROUPS.map(
            ([group, names]) => html`<tr>
              <th scope="row">${group}</th>
              ${entries.map((entry) => {
                const summary = groupSummary(names, entry.items);
                return html`<td class="${summary.differs ? "differs" : "equal"}">${summary.text}</td>`;
              })}
            </tr>`,
          )}
          <tr>
            <th scope="row">Check file</th>
            ${entries.map(
              (entry) =>
                html`<td><a href="${`${REPOSITORY}/blob/main/${entry.reference}`}">${entry.reference.split("/").at(-1)}</a></td>`,
            )}
          </tr>
        </tbody>
      </table>
    </div>`;
}

function leftOut(/** @type {Font} */ font) {
  return html`<div class="part-body">
      <p>
        These characters of ${font.replaces} have no glyph in ${font.familyName} yet. Its
        description lists each with the reason, and the check leaves them out of its counts.
      </p>
    </div>
    <div class="table-wrap wide">
      <table class="left-out">
        <thead><tr><th scope="col">Characters</th><th scope="col">Reason</th></tr></thead>
        <tbody>
          ${font.notCovered.map(
            (item) => html`<tr><td><code>${item.characters}</code></td><td>${item.reason}</td></tr>`,
          )}
        </tbody>
      </table>
    </div>`;
}

function files(/** @type {Font} */ font) {
  return html`<div class="part-body">
      <p>
        Each face as the CDN serves it. The description,
        <a href="${`${CDN}/${font.slug}/compatifont.toml`}"><code>compatifont.toml</code></a>, and
        <a href="${`${CDN}/${font.slug}/SHA256SUMS`}"><code>SHA256SUMS</code></a> hold the same
        SHA-256 digests, and <a href="${`${font.folderUrl}/FONTLOG.txt`}"><code>FONTLOG.txt</code></a>
        tells the font’s history.
      </p>
    </div>
    <div class="table-wrap wide">
      <table class="files stack">
        <thead>
          <tr><th scope="col">Style</th><th scope="col" class="number">Weight</th><th scope="col">File</th><th scope="col" class="number">Size</th><th scope="col">SHA-256</th></tr>
        </thead>
        <tbody>
          ${font.faces.map(
            (face) => html`<tr>
              <th scope="row">${face.subfamilyName}</th>
              <td data-label="Weight" class="number">${face.weight}</td>
              <td data-label="File"><a href="${face.url}" download>${face.filename}</a></td>
              <td data-label="Size" class="number">${size(face.bytes)}</td>
              <td data-label="SHA-256"><code class="digest">${face.sha256}</code></td>
            </tr>`,
          )}
        </tbody>
      </table>
    </div>`;
}

function installation(/** @type {Font} */ font) {
  const css = font.faces
    .map(
      (face) => `@font-face {
  font-family: "${font.familyName}";
  src: url("${face.url}") format("truetype");
  font-weight: ${face.weight};
  font-style: ${face.style};
}`,
    )
    .join("\n\n");
  return html`<div class="part-body install">
    <p>
      Download each face from <a href="#files">Files</a>, or load the faces straight from the CDN on
      a web page:
    </p>
    ${code("CSS", `the CSS for ${font.familyName}`, css)}
    <p>To copy only this font into your own site with the npm package:</p>
    ${code("Shell", "the sync command", `npx @compatifont/fonts sync --out public/fonts --families ${font.slug}`)}
    ${font.hasCrate
      ? html`<p>To compile it into a Rust program:</p>
          ${code("Shell", "the cargo command", `cargo add compatifont-${font.slug} --features files`)}`
      : ""}
  </div>`;
}

function credits(/** @type {Font} */ font) {
  return html`<div class="part-body credits">${font.credits}</div>`;
}

function license(/** @type {Font} */ font) {
  return html`<div class="part-body">
    <p>
      ${font.familyName} is under the SIL Open Font License 1.1, in
      <a href="${`${font.folderUrl}/OFL.txt`}"><code>OFL.txt</code></a>.
    </p>
  </div>`;
}

function pager(/** @type {readonly Font[]} */ fonts, /** @type {Font} */ font) {
  const index = fonts.indexOf(font);
  const previous = fonts[index - 1];
  const next = fonts[index + 1];
  return html`<nav class="pager" aria-label="Fonts">
    ${previous ? html`<a rel="prev" href="${`/fonts/${previous.slug}`}"><span>Previous</span> ${previous.familyName}</a>` : html`<span></span>`}
    ${next ? html`<a rel="next" href="${`/fonts/${next.slug}`}"><span>Next</span> ${next.familyName}</a>` : ""}
  </nav>`;
}

/**
 * @param {Font} font
 * @param {readonly Font[]} fonts
 * @param {import("./html.mjs").Html} wordmark
 */
export function fontPage(font, fonts, wordmark) {
  const comparison = font.replaces
    ? part({
        id: "comparison",
        title: "Comparison",
        body: html`<div class="part-body">
            <p>
              The same text in ${font.familyName} and, if your computer has it, in
              ${font.replaces}, with the width of every line in both.
            </p>
          </div>
          <div class="compare" data-compare data-slug="${font.slug}"></div>`,
      })
    : "";
  const body = html`${header(font, fonts.length)}
    ${part({ id: "specimen", title: "Specimen", body: specimen(font) })}
    ${part({ id: "characters", title: "Characters", body: characters(font) })}
    ${comparison}
    ${font.entries.length > 0 ? part({ id: "results", title: "Measured results", body: results(font) }) : ""}
    ${font.notCovered.length > 0 ? part({ id: "left-out", title: "Characters left out", body: leftOut(font) }) : ""}
    ${part({ id: "files", title: "Files", body: files(font) })}
    ${part({ id: "installation", title: "Installation", body: installation(font) })}
    ${part({ id: "credits", title: "Credits", body: credits(font) })}
    ${part({ id: "license", title: "License", body: license(font) })}
    ${pager(fonts, font)}`;
  const standsInShort =
    font.standsInFor.length > 2
      ? `${font.standsInFor[0]} and ${font.standsInFor[1]}`
      : list(font.standsInFor);
  const title = font.replaces
    ? `${font.familyName}: open replacement for ${font.replaces}`
    : `${font.familyName}: open ${standsInShort} replacement`;
  const description = font.replaces
    ? `${font.familyName} is a metric-compatible open replacement for ${font.replaces} with matching advance widths and line heights, free under OFL 1.1.`
    : `${font.familyName} is an open font providing Unicode symbols for ${list(font.standsInFor)}, free under OFL 1.1.`;
  const pageUrl = `${SITE}/fonts/${font.slug}`;
  const jsonLd = {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "BreadcrumbList",
        itemListElement: [
          { "@type": "ListItem", position: 1, name: "Compatifont", item: `${SITE}/` },
          { "@type": "ListItem", position: 2, name: "Fonts", item: `${SITE}/#fonts` },
          { "@type": "ListItem", position: 3, name: font.familyName, item: pageUrl },
        ],
      },
      {
        "@type": "CreativeWork",
        name: font.familyName,
        ...(font.replaces ? { alternateName: font.replaces } : {}),
        description,
        version: font.version,
        url: pageUrl,
        license: "https://openfontlicense.org/",
        isAccessibleForFree: true,
        encodingFormat: "font/ttf",
        distribution: font.faces.map((face) => ({
          "@type": "DataDownload",
          name: `${font.familyName} ${face.subfamilyName}`,
          encodingFormat: "font/ttf",
          contentUrl: face.url,
        })),
      },
    ],
  };
  return document({
    title,
    description,
    path: `/fonts/${font.slug}`,
    script: "/src/font.ts",
    body,
    wordmark,
    fonts,
    bodyAttributes: ` data-slug="${font.slug}"`,
    jsonLd,
  });
}
