// @ts-check
/**
 * The items, groups, results and levels of docs/SPEC.md, as the crate `compatifont` reads them
 * (crates/compatifont/src/item.rs and item_result.rs).
 */

/** @typedef {"widths" | "layout"} Level */

/**
 * A result as a description's `[compatible_with.items]` holds it: a bare string, or a table for
 * `within`, `subset` and `superset`.
 * @typedef {string | { result: string, tolerance?: number, missing?: number, extra?: number }} Result
 */

/** The groups of items, in the order of the specification's table. */
export const GROUPS = /** @type {const} */ ([
  ["Widths", ["hmtx.advanceWidth"]],
  ["Glyph bounds", ["glyf.xMin", "glyf.yMin", "glyf.xMax", "glyf.yMax"]],
  ["Small sizes", ["hdmx", "LTSH", "gasp"]],
  ["Kerning", ["kern", "GPOS.kern"]],
  [
    "Line",
    [
      "hhea.ascender",
      "hhea.descender",
      "hhea.lineGap",
      "OS/2.sTypoAscender",
      "OS/2.sTypoDescender",
      "OS/2.sTypoLineGap",
      "OS/2.usWinAscent",
      "OS/2.usWinDescent",
      "VDMX",
    ],
  ],
  [
    "Placement",
    [
      "OS/2.xAvgCharWidth",
      "OS/2.sxHeight",
      "OS/2.sCapHeight",
      "post.underlinePosition",
      "post.underlineThickness",
      "OS/2.yStrikeoutPosition",
      "OS/2.yStrikeoutSize",
      "OS/2.ySubscriptXSize",
      "OS/2.ySubscriptYSize",
      "OS/2.ySubscriptXOffset",
      "OS/2.ySubscriptYOffset",
      "OS/2.ySuperscriptXSize",
      "OS/2.ySuperscriptYSize",
      "OS/2.ySuperscriptXOffset",
      "OS/2.ySuperscriptYOffset",
    ],
  ],
  [
    "Style",
    [
      "OS/2.usWeightClass",
      "OS/2.usWidthClass",
      "OS/2.fsSelection",
      "OS/2.panose",
      "OS/2.ulCodePageRange",
      "post.italicAngle",
      "post.isFixedPitch",
    ],
  ],
  ["Characters", ["cmap"]],
  ["Shaping", ["GSUB", "GPOS"]],
  ["Special tables", ["MATH", "vhea", "vmtx", "VORG"]],
]);

/** The groups whose items must all be `equal` or `absent` for the level `layout`. */
const LAYOUT_GROUPS = ["Widths", "Small sizes", "Kerning", "Line", "Placement", "Shaping"];

/** @param {Result | undefined} result */
export function resultName(result) {
  if (result === undefined) {
    return "unchecked";
  }
  return typeof result === "string" ? result : result.result;
}

/** Whether a result lets its item count toward a level: `equal` or `absent`. */
function isSame(/** @type {Result | undefined} */ result) {
  const name = resultName(result);
  return name === "equal" || name === "absent";
}

/**
 * The highest level that `items` reach, or null when they reach none. An item that is not listed
 * is unchecked and reaches no level.
 * @param {Readonly<Record<string, Result>>} items
 * @returns {Level | null}
 */
export function levelOf(items) {
  if (!isSame(items["hmtx.advanceWidth"])) {
    return null;
  }
  const layoutItemsSame = GROUPS.filter(([group]) => LAYOUT_GROUPS.includes(group)).every(
    ([, names]) => names.every((name) => isSame(items[name])),
  );
  const characters = resultName(items.cmap);
  const charactersKept = characters === "equal" || characters === "superset";
  return layoutItemsSame && charactersKept ? "layout" : "widths";
}

/** A result in words, with its number where it has one: "subset, 12 missing". */
export function resultText(/** @type {Result | undefined} */ result) {
  if (result === undefined || typeof result === "string") {
    return resultName(result);
  }
  if (result.result === "within" && result.tolerance !== undefined) {
    return `within ${result.tolerance}`;
  }
  if (result.result === "subset" && result.missing !== undefined) {
    return `subset, ${result.missing.toLocaleString("en-US")} missing`;
  }
  if (result.result === "superset" && result.extra !== undefined) {
    return `superset, ${result.extra.toLocaleString("en-US")} extra`;
  }
  return result.result;
}

/** Whether a result says that the two fonts differ: `differs`, or `subset` for characters. */
function isDifferent(/** @type {Result | undefined} */ result) {
  const name = resultName(result);
  return name === "differs" || name === "subset";
}

/**
 * One group's results in a few words: "equal" when every item is equal, else each item that is
 * not, and how many of the others are equal; `differs` when an item differs.
 * @param {readonly string[]} names
 * @param {Readonly<Record<string, Result>>} items
 * @returns {{ text: string, differs: boolean }}
 */
export function groupSummary(names, items) {
  const results = names.map((name) => ({ name, result: items[name] }));
  if (results.every(({ result }) => resultName(result) === "equal")) {
    return { text: "equal", differs: false };
  }
  if (names.length === 1) {
    const [only] = results;
    return { text: resultText(only?.result), differs: isDifferent(only?.result) };
  }
  const others = results.filter(({ result }) => resultName(result) !== "equal");
  const equal = results.length - others.length;
  const byResult = new Map();
  for (const { name, result } of others) {
    const text = resultText(result);
    byResult.set(text, [...(byResult.get(text) ?? []), name]);
  }
  const parts = [...byResult].map(([text, group]) =>
    group.length === names.length ? `all ${text}` : `${group.join(", ")} ${text}`,
  );
  if (equal > 0) {
    parts.push(`${equal} equal`);
  }
  return { text: parts.join("; "), differs: others.some(({ result }) => isDifferent(result)) };
}
