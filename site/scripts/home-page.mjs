// @ts-check
/** The home page: what Compatifont is, the fonts, the comparison, installation and the format. */
import { CDN, REPOSITORY, RELEASES_LATEST, mainEntry, measuredWidths, scriptName } from "./catalog.mjs";
import { familyLabel, html, list } from "./html.mjs";
import { code, document, part } from "./layout.mjs";

/**
 * @typedef {import("./catalog.mjs").Font} Font
 * @typedef {import("./catalog.mjs").Entry} Entry
 */

/** Entries limited to some scripts that reach a higher level than the main entry. */
function higherEntries(/** @type {Font} */ font) {
  const main = mainEntry(font);
  return font.entries.filter((entry) => entry.scripts !== null && entry.level === "layout" && main?.level !== "layout");
}

const SPEC = `${REPOSITORY}/blob/main/docs/SPEC.md`;

function opening(/** @type {readonly Font[]} */ fonts) {
  const arimo = fonts.find((font) => font.slug === "arimo-cf");
  return html`<section class="opening" aria-labelledby="page-title">
    <h1 class="visually-hidden" id="page-title">Compatifont</h1>
    <p class="lead">
      Compatifont is a collection of open fonts that replace the fonts of Windows and Office,
      from Arial, Calibri and Times New Roman to Yu Gothic, Microsoft YaHei, SimSun and Malgun
      Gothic. Each font keeps the advance widths of the font it replaces, so a document breaks its
      lines and pages in the same places.
    </p>
    <div class="opening-body">
      <p>
        The fonts are free to use and to share under the SIL Open Font License. Their letters are
        drawn from open fonts such as Arimo, Carlito and Noto CJK, while their advance widths and
        line heights are those of the fonts they replace. For every font, a check file records which
        values equal the closed font’s and which still differ.
      </p>
      <p>
        Compatifont is also a file format and a checker that work for any font. A
        <code>compatifont.toml</code> file names the fonts that a font can replace, and
        <code>compatifont check</code> measures that claim against the font files.
      </p>
      <p class="actions">
        <a href="${RELEASES_LATEST}">Download fonts (latest release)</a>
        <a href="${REPOSITORY}">Source code on GitHub</a>
      </p>
    </div>
    <figure class="plate" id="plate" data-matched="Arial" data-subfamily="Bold">
      <div class="plate-type">
        <div class="plate-words">
          <span class="plate-own">Hamburgefonstiv</span>
          <span class="plate-matched" aria-hidden="true">Hamburgefonstiv</span>
        </div>
      </div>
      <figcaption>
        <span>
          ${arimo ? familyLabel(arimo.familyName) : ""} Bold. Type designers try a typeface on the
          word Hamburgefonstiv, which holds most of the shapes that the other letters are made of.
        </span>
        <span class="plate-note" hidden>
          The red outline is Arial Bold from this computer, at the same size and place. Each letter
          stands on Arial’s advance, so the word ends at the same point.
        </span>
      </figcaption>
    </figure>
  </section>`;
}

/** The level of a font in words, with the mark of its footnote. */
function levelCell(/** @type {Font} */ font, /** @type {number | null} */ note) {
  const main = mainEntry(font);
  if (!main) {
    return "none";
  }
  return html`${main.level ?? "none"}${note === null ? "" : html`<sup><a href="${`#note-${note}`}" id="${`ref-${note}`}">${note}</a></sup>`}`;
}

function catalogue(/** @type {readonly Font[]} */ fonts) {
  /** @type {{ number: number, font: Font, entries: Entry[] }[]} */
  const notes = [];
  const rows = fonts.map((font) => {
    const higher = higherEntries(font);
    const note = higher.length > 0 ? notes.length + 1 : null;
    if (note !== null) {
      notes.push({ number: note, font, entries: higher });
    }
    const main = mainEntry(font);
    const replaces = font.replaces ?? list(font.standsInFor);
    return html`<li class="entry">
      <span class="entry-number">${font.number}</span>
      <span class="entry-replaces"><span class="visually-hidden">Replaces </span>${replaces}</span>
      <a class="entry-name" href="${`/fonts/${font.slug}/`}">${font.nameOutline.svg(font.familyName)}<span class="visually-hidden">${font.familyName}</span></a>
      <dl class="entry-facts">
        <div><dt>Advance widths</dt><dd>${main?.check ? measuredWidths(main.check) : "none shared, by a map of characters"}</dd></div>
        <div><dt>Level</dt><dd>${levelCell(font, note)}</dd></div>
        <div><dt>Styles</dt><dd>${font.faces.length}</dd></div>
      </dl>
    </li>`;
  });
  return html`<div class="part-body">
      <p>
        Each font tracks the layout of one font of Windows or Office, named before it. The
        <abbr title="Compatifont">CF</abbr> at the end of each name stands for Compatifont,
        setting it apart from the open base font it builds on. A place is
        one character in one style, and the advance widths count the places where the
        check compared the two fonts. The level is <em>widths</em> when every advance width is
        equal, and <em>layout</em> when every value that text layout reads is equal too. The
        <a href="${SPEC}">specification</a> lists those values.
      </p>
    </div>
    <div class="catalogue">
      <div class="entry entry-head" aria-hidden="true">
        <span class="entry-number">No.</span>
        <span class="entry-replaces">Replaces</span>
        <span class="entry-name">Font</span>
        <span class="entry-facts"><span>Advance widths</span><span>Level</span><span>Styles</span></span>
      </div>
      <ol class="entries">
        ${rows}
      </ol>
      <ol class="notes">
        ${notes.map(
          ({ number, font, entries }) => html`<li id="${`note-${number}`}">
            ${font.familyName} reaches <em>layout</em> in
            ${list(entries.flatMap((entry) => (entry.scripts ?? []).map(scriptName)))}, and
            <em>${mainEntry(font)?.level}</em> in all of ${mainEntry(font)?.familyName}.
            <a href="${`#ref-${number}`}" aria-label="Back to the table">↩</a>
          </li>`,
        )}
      </ol>
    </div>`;
}

function comparison() {
  return html`<div class="part-body">
      <p>
        This tool sets your text in a Compatifont font and, if your computer has it, in the font
        that it replaces, then measures every line in both. Kerning and ligatures stay off unless
        you turn them on, so the width of a line is the sum of its advance widths.
      </p>
    </div>
    <div class="compare" data-compare></div>`;
}

function installation() {
  return html`<div class="part-body install">
    <h3>Desktop</h3>
    <p>
      Each font’s page links every <code>.ttf</code> face straight from the CDN, and the
      <a href="${RELEASES_LATEST}">latest GitHub release</a> holds release archives. Install the
      faces as you install any font.
    </p>
    <h3>Linux</h3>
    <p>These commands download every font with SHA-256 verification and refresh the font cache.</p>
    ${code("Shell", "the Linux install commands", `npx @compatifont/fonts sync --out ~/.local/share/fonts/compatifont
fc-cache -f`)}
    <p>
      To make programs that ask for Arial use Arimo CF, and the same for the other fonts, write
      fontconfig aliases from a clone of the repository:
    </p>
    ${code("Shell", "the fontconfig commands", `cargo install compatifont-cli
git clone ${REPOSITORY} && cd compatifont
mkdir -p ~/.config/fontconfig/conf.d
compatifont export fontconfig > ~/.config/fontconfig/conf.d/60-compatifont.conf`)}
    <h3>Web pages</h3>
    <p>
      The CDN serves every face with open CORS and a cache of one year, so a page can load a font
      straight from it:
    </p>
    ${code("CSS", "the CSS", `@font-face {
  font-family: "Celeborn CF";
  src: url("${CDN}/celeborn-cf/files/CelebornCF-Regular.ttf") format("truetype");
  font-weight: 400;
  font-style: normal;
}

body { font-family: "Celeborn CF", Calibri, sans-serif; }`)}
    <h3>JavaScript</h3>
    <p>
      The npm package holds the catalog of fonts and a fetcher that downloads the faces of a font
      when they are needed and checks each against its SHA-256.
    </p>
    ${code("Shell", "the npm install command", `npm install @compatifont/fonts`)}
    ${code("JavaScript", "the JavaScript example", `import { fontFetcher, resolveFamily } from "@compatifont/fonts";

resolveFamily("Calibri")?.familyName; // "Celeborn CF"
const fetchFont = fontFetcher();
const faces = await fetchFont("Calibri"); // Uint8Array[], each checked against its SHA-256`)}
    <p>To serve the files from your own site, copy them into it and point the fetcher there:</p>
    ${code("Shell", "the sync command", `npx @compatifont/fonts sync --out public/fonts`)}
    ${code("JavaScript", "the fetcher option", `const fetchFont = fontFetcher({ baseUrl: "/fonts" });`)}
    <h3>Rust</h3>
    <p>
      The crate <code>compatifont-fonts</code> compiles the Latin and symbol fonts into a program,
      with one feature for each font. The <code>compatifont</code> crate with its
      <code>known</code> feature carries every published family’s description, including the larger
      East Asian families hosted on the CDN.
    </p>
    ${code("Shell", "the cargo command", `cargo add compatifont-fonts --features arimo-cf`)}
  </div>`;
}

function format() {
  return html`<div class="part-body">
    <p>
      A description is a TOML file, <code>compatifont.toml</code>, about one font family. It lists
      the family’s files with their SHA-256, and for each font that the family can replace, the
      items that are equal. An item is one value or table of a font, named as OpenType names it,
      such as <code>hhea.ascender</code> or <code>GPOS.kern</code>. An item that the file does not
      list is unchecked.
    </p>
    <p>
      Carlito’s maker says that Carlito has the advance widths of Calibri. Carlito’s
      <a href="${`${REPOSITORY}/blob/main/examples/carlito/compatifont.toml`}">description</a>
      records the claim like this:
    </p>
    ${code("TOML", "the description example", `[[compatible_with]]
family_name = "Calibri"
basis = "maker"
reference = "https://github.com/googlefonts/carlito"

[compatible_with.subfamilies]
Regular = "Regular"
Bold = "Bold"
Italic = "Italic"
"Bold Italic" = "Bold Italic"

[compatible_with.items]
"hmtx.advanceWidth" = "equal"`)}
    <p>
      The <code>basis</code> says where a claim comes from: <code>maker</code> for the font’s
      maker, <code>list</code> for a known list of substitutes, and <code>check</code> when
      <code>compatifont check</code> measured the files. A check file stores results, counts,
      versions and SHA-256 digests, and never a table or an outline of either font, so it can be
      published even when the closed font’s license forbids sharing the font.
    </p>
    <p>
      The <a href="${SPEC}">specification</a> defines every item and level. The Rust crate
      <code>compatifont</code> reads descriptions and chooses a replacement for a font that a
      document asks for, and <code>compatifont-cli</code> runs the checks.
    </p>
  </div>`;
}

function claims(/** @type {readonly import("./catalog.mjs").ClaimRow[]} */ rows) {
  return html`<div class="part-body">
      <p>
        Many open fonts claim the widths of a closed font. Measured against the fonts that come
        with Windows and Office, most of these claims hold for some characters only. Each row is
        one check, stored in the repository’s <code>examples/</code> folder.
      </p>
    </div>
    <div class="table-wrap wide">
      <table class="claims stack">
        <thead>
          <tr><th scope="col">Font</th><th scope="col">Replaces</th><th scope="col">Claimed</th><th scope="col">Measured advance widths</th></tr>
        </thead>
        <tbody>
          ${rows.map(
            (row) => html`<tr>
              <th scope="row"><a href="${row.homepage}">${row.font}</a></th>
              <td data-label="Replaces">${row.replaces}</td>
              <td data-label="Claimed">${row.claim}</td>
              <td data-label="Measured" class="${row.equal ? "equal" : "differs"}">${row.measured}</td>
            </tr>`,
          )}
        </tbody>
      </table>
    </div>`;
}

/**
 * @param {ReturnType<typeof import("./catalog.mjs").readCatalog>} catalog
 * @param {import("./html.mjs").Html} wordmark
 */
export function homePage({ fonts, claims: claimRows }, wordmark) {
  const body = html`${opening(fonts)}
    ${part({ id: "fonts", title: "Fonts", body: catalogue(fonts) })}
    ${part({ id: "comparison", title: "Comparison", body: comparison() })}
    ${part({ id: "installation", title: "Installation", body: installation() })}
    ${part({ id: "format", title: "Description format", body: format() })}
    ${part({ id: "other-fonts", title: "Other makers’ fonts", body: claims(claimRows) })}`;
  return document({
    title: "Compatifont: open fonts with the widths of Windows and Office fonts",
    description:
      "Open fonts that replace Arial, Calibri, Times New Roman, SimSun, Microsoft YaHei, Yu Gothic, Malgun Gothic and other Windows and Office fonts with the same advance widths, plus a format and checker for font compatibility.",
    path: "/",
    script: "/src/home.ts",
    body,
    wordmark,
    fonts,
  });
}
