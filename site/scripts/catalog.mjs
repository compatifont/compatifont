// @ts-check
/**
 * Reads what the site shows from the repository: each published font's description, recipe,
 * checks, README credits and files in `fonts/`, and the other makers' descriptions and checks in
 * `examples/`. Nothing here is typed in by hand; the order of the fonts is the order of the
 * README's fonts table, which tools/readme_table.py writes.
 */
import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { parse } from "smol-toml";
import { count } from "./html.mjs";
import { levelOf } from "./levels.mjs";
import { markdownToHtml, section } from "./markdown.mjs";
import { OutlineFont } from "./outline.mjs";
import { resolveFontFile } from "../../scripts/bucket-fetch.mjs";

export const REPOSITORY = "https://github.com/osolmaz/compatifont";

/**
 * The release whose faces the pages load and link from cdn.compatifont.com: the one that the npm
 * package downloads by default, read from its `DEFAULT_REF` so that the two never drift apart.
 */
function cdnTag() {
  const source = readFileSync(new URL("../../packages/fonts/src/index.ts", import.meta.url), "utf8");
  const tag = /^export const DEFAULT_REF = "(v\d+\.\d+\.\d+)";$/m.exec(source)?.[1];
  if (!tag) {
    throw new Error("packages/fonts/src/index.ts has no DEFAULT_REF");
  }
  return tag;
}

export const CDN = `https://cdn.compatifont.com/${cdnTag()}`;
/** The latest GitHub release that carries the zip files of the fonts. */
export const ZIP_TAG = "v0.1.0";
export const RELEASE_DOWNLOADS = `${REPOSITORY}/releases/download/${ZIP_TAG}`;

/** ISO 15924 codes in words, as the README's widths table writes them. */
const SCRIPT_NAMES = /** @type {Record<string, string>} */ ({
  Arab: "Arabic",
  Armn: "Armenian",
  Bopo: "Bopomofo",
  Copt: "Coptic",
  Cyrl: "Cyrillic",
  Geor: "Georgian",
  Grek: "Greek",
  Hang: "Hangul",
  Hani: "Han",
  Hebr: "Hebrew",
  Hira: "Hiragana",
  Kana: "Katakana",
  Latn: "Latin",
  Zinh: "combining marks",
  Zyyy: "common signs",
  Zzzz: "unassigned",
});

/** @param {string} code */
export function scriptName(code) {
  return SCRIPT_NAMES[code] ?? code;
}

/**
 * @typedef {import("./levels.mjs").Result} Result
 * @typedef {import("./levels.mjs").Level} Level
 *
 * @typedef {object} Face
 * @property {string} filename
 * @property {string} subfamilyName
 * @property {number} weight
 * @property {"normal" | "italic"} style
 * @property {string} sha256
 * @property {number} bytes
 * @property {string} url
 *
 * @typedef {object} Check what one check file measured, by counts
 * @property {string} path the check's path in the repository
 * @property {string} matchedVersion
 * @property {readonly string[]} matchedSubfamilies
 * @property {number} compared places whose advance widths were compared
 * @property {number} differing
 * @property {readonly string[]} scripts the scripts whose widths were compared
 * @property {readonly string[]} differingScripts
 *
 * @typedef {object} Entry one `[[compatible_with]]` entry
 * @property {string} familyName the matched font
 * @property {string | undefined} version
 * @property {string} basis
 * @property {string} reference
 * @property {readonly string[] | null} scripts
 * @property {Readonly<Record<string, string>>} subfamilies described subfamily to matched
 * @property {Readonly<Record<string, Result>>} items
 * @property {Level | null} level
 * @property {Check | null} check
 *
 * @typedef {object} Font a font that this repository publishes
 * @property {string} slug
 * @property {number} number its place in the README's order, from 1
 * @property {string} familyName
 * @property {string} version
 * @property {string} license
 * @property {readonly Face[]} faces
 * @property {readonly Entry[]} entries
 * @property {string | null} replaces the recipe's `office`
 * @property {readonly string[]} standsInFor the recipe's `stands_in_for`
 * @property {string} base the main base, or the merged fonts
 * @property {readonly { characters: string, reason: string }[]} notCovered
 * @property {import("./html.mjs").Html} credits
 * @property {OutlineFont} outline its Regular face
 * @property {OutlineFont} nameOutline the face that draws its name: its own, or for a font that
 *   does not draw its name, the Regular face of the last of its merged fonts, as tools/cover.py
 * @property {string} folderUrl
 * @property {string} zipUrl
 *
 * @typedef {object} ClaimRow one check of another maker's font, as the README's widths table
 * @property {string} font
 * @property {string} homepage
 * @property {string} replaces
 * @property {string} claim
 * @property {string} measured
 * @property {boolean} equal
 */

/** @param {string} file */
function readToml(file) {
  return /** @type {Record<string, any>} */ (parse(readFileSync(file, "utf8")));
}

/** The slugs of the README's fonts table, in its order. */
function readmeOrder(/** @type {string} */ repoDir) {
  const readme = readFileSync(path.join(repoDir, "README.md"), "utf8");
  const start = readme.indexOf("<!-- readme_table.py: fonts -->");
  const end = readme.indexOf("<!-- readme_table.py: end -->", start);
  if (start < 0 || end < 0) {
    throw new Error("README.md has no fonts table between the readme_table.py marks");
  }
  return [...readme.slice(start, end).matchAll(/\]\(fonts\/([^/)]+)\/\)/g)].map((match) => match[1] ?? "");
}

/**
 * @param {string} repoDir
 * @param {string} reference
 * @returns {Check}
 */
function readCheck(repoDir, reference) {
  const check = readToml(path.join(repoDir, reference));
  const widths = check.items["hmtx.advanceWidth"];
  const scripts = /** @type {Record<string, string>} */ (widths.scripts ?? {});
  return {
    path: reference,
    matchedVersion: check.matched.version,
    matchedSubfamilies: check.matched.fonts.map((/** @type {any} */ font) => font.subfamily_name),
    compared: widths.compared,
    differing: widths.differing,
    scripts: Object.keys(scripts),
    differingScripts: Object.entries(scripts)
      .filter(([, result]) => result !== "equal")
      .map(([code]) => code),
  };
}

/**
 * @param {string} repoDir
 * @param {any} entry
 * @returns {Entry}
 */
function readEntry(repoDir, entry) {
  const items = entry.items ?? {};
  return {
    familyName: entry.family_name,
    version: entry.version,
    basis: entry.basis,
    reference: entry.reference,
    scripts: entry.scripts ?? null,
    subfamilies: entry.subfamilies ?? {},
    items,
    level: levelOf(items),
    check: entry.basis === "check" ? readCheck(repoDir, entry.reference) : null,
  };
}

/**
 * @param {string} repoDir
 * @param {string} slug
 * @param {any} description
 * @returns {{ faces: Face[], paths: Map<string, string> }}
 */
function readFaces(repoDir, slug, description) {
  const fontsRoot = path.join(repoDir, "fonts");
  const paths = new Map();
  const faces = description.fonts.map((/** @type {any} */ entry) => {
    const { filePath, bytes } = resolveFontFile(
      repoDir,
      fontsRoot,
      slug,
      entry.filename,
      entry.sha256,
    );
    paths.set(entry.filename, filePath);
    return {
      filename: entry.filename,
      subfamilyName: entry.subfamily_name,
      weight: entry.weight,
      style: entry.style,
      sha256: entry.sha256,
      bytes: bytes.byteLength,
      url: `${CDN}/${slug}/files/${entry.filename}`,
    };
  });
  return { faces, paths };
}

/**
 * The Regular face of the last merged font, which draws the text of a font of symbols.
 * @param {string} repoDir
 * @param {readonly { folder: string, files: Record<string, string> }[]} merged
 */
function mergedTextFace(repoDir, merged) {
  const last = merged.at(-1);
  const file = Object.keys(last?.files ?? {}).find((name) => name.endsWith("-Regular.ttf"));
  if (!last || !file) {
    throw new Error("a font that does not draw its name needs a merged font with a Regular face");
  }
  return new OutlineFont(path.join(repoDir, last.folder, file));
}

/**
 * @param {string} repoDir
 * @param {string} slug
 * @param {number} number
 * @returns {Font}
 */
function readFont(repoDir, slug, number) {
  const folder = path.join(repoDir, "fonts", slug);
  const description = readToml(path.join(folder, "compatifont.toml"));
  const recipe = readToml(path.join(folder, "recipe.toml"));
  const { faces, paths } = readFaces(repoDir, slug, description);
  const regular = faces.find((face) => face.subfamilyName === "Regular") ?? faces[0];
  if (!regular) {
    throw new Error(`${slug}: compatifont.toml lists no fonts`);
  }
  const folderUrl = `${REPOSITORY}/tree/main/fonts/${slug}`;
  const readme = readFileSync(path.join(folder, "README.md"), "utf8");
  const merged = /** @type {{ name: string, folder: string, files: Record<string, string> }[]} */ (
    recipe.merged ?? []
  );
  const outline = new OutlineFont(paths.get(regular.filename) ?? path.join(folder, "files", regular.filename));
  return {
    slug,
    number,
    familyName: description.family_name,
    version: description.version,
    license: description.spdx_license,
    faces,
    entries: (description.compatible_with ?? []).map((/** @type {any} */ entry) => readEntry(repoDir, entry)),
    replaces: recipe.office ?? null,
    standsInFor: recipe.stands_in_for ?? [],
    base: recipe.base?.name ?? merged.map((font) => font.name).join(", "),
    notCovered: (description.compatible_with ?? []).flatMap((/** @type {any} */ entry) => entry.not_covered ?? []),
    credits: markdownToHtml(section(readme, "Credits"), folderUrl),
    outline,
    nameOutline: outline.maps(description.family_name) ? outline : mergedTextFace(repoDir, merged),
    folderUrl,
    zipUrl: `${RELEASE_DOWNLOADS}/${slug}-${description.version}.zip`,
  };
}

/** What the entries of `family` with basis `maker` or `list` claim, as the README writes it. */
function claim(/** @type {any} */ description, /** @type {string} */ family) {
  const names = /** @type {Record<string, string>} */ ({ "GPOS.kern": "kerning", "hmtx.advanceWidth": "widths" });
  const said = (description.compatible_with ?? [])
    .filter((/** @type {any} */ entry) => entry.family_name === family && ["maker", "list"].includes(entry.basis))
    .flatMap((/** @type {any} */ entry) =>
      Object.entries(entry.items ?? {}).map(([item, result]) => {
        const name = names[item] ?? item;
        return result === "equal" ? `equal ${name}` : `${name} ${result}`;
      }),
    );
  return [...new Set(said)].join(", ") || "no claim";
}

/** The entry for all of a matched font's characters: the one without `scripts`. */
export function mainEntry(/** @type {Font} */ font) {
  return font.entries.find((entry) => entry.scripts === null) ?? font.entries[0];
}

/** @param {Check} check */
export function measuredWidths(check) {
  if (check.differing === 0) {
    return `equal in all ${count(check.compared)} places`;
  }
  const where = check.differingScripts.map(scriptName).join(", ");
  return `differ in ${count(check.differing)} of ${count(check.compared)} places${where ? `: ${where}` : ""}`;
}

/** One row for each check in `examples/`, in the order of the checks' file names. */
function readClaims(/** @type {string} */ repoDir) {
  const examplesDir = path.join(repoDir, "examples");
  /** @type {{ file: string, row: ClaimRow }[]} */
  const rows = [];
  for (const folder of readdirSync(examplesDir).sort()) {
    const description = readToml(path.join(examplesDir, folder, "compatifont.toml"));
    const checksDir = path.join(examplesDir, folder, "checks");
    if (!existsSync(checksDir)) {
      continue;
    }
    for (const file of readdirSync(checksDir).filter((name) => name.endsWith(".toml"))) {
      const reference = path.join("examples", folder, "checks", file);
      const raw = readToml(path.join(repoDir, reference));
      const check = readCheck(repoDir, reference);
      const only = check.matchedSubfamilies.length === 1 ? ` (${check.matchedSubfamilies[0]} only)` : "";
      rows.push({
        file,
        row: {
          font: `${description.family_name} ${description.version}`,
          homepage: description.homepage,
          replaces: `${raw.matched.family_name} ${raw.matched.version}${only}`,
          claim: claim(description, raw.matched.family_name),
          measured: measuredWidths(check),
          equal: check.differing === 0,
        },
      });
    }
  }
  return rows.sort((a, b) => a.file.localeCompare(b.file)).map(({ row }) => row);
}

/** @param {string} repoDir */
export function readCatalog(repoDir) {
  const fonts = readmeOrder(repoDir).map((slug, index) => readFont(repoDir, slug, index + 1));
  return { fonts, claims: readClaims(repoDir) };
}
