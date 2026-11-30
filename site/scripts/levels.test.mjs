// @ts-check
import assert from "node:assert/strict";
import { test } from "node:test";
import { GROUPS, groupSummary, levelOf, resultText } from "./levels.mjs";

/** Every item of the layout groups equal, and cmap as given. */
function layoutItems(/** @type {import("./levels.mjs").Result} */ cmap) {
  /** @type {Record<string, import("./levels.mjs").Result>} */
  const items = { cmap };
  for (const [group, names] of GROUPS) {
    if (["Widths", "Small sizes", "Kerning", "Line", "Placement", "Shaping"].includes(group)) {
      for (const name of names) {
        items[name] = "equal";
      }
    }
  }
  return items;
}

test("levels come from the items, as in the crate's tests", () => {
  assert.equal(levelOf({}), null);
  assert.equal(levelOf({ "hmtx.advanceWidth": "equal" }), "widths");
  assert.equal(levelOf({ "hmtx.advanceWidth": "differs" }), null);
  assert.equal(levelOf(layoutItems("equal")), "layout");
  assert.equal(levelOf(layoutItems({ result: "superset", extra: 3 })), "layout");
  assert.equal(levelOf(layoutItems({ result: "subset", missing: 3 })), "widths");
  assert.equal(levelOf({ ...layoutItems("equal"), GSUB: "differs" }), "widths");
  assert.equal(levelOf({ ...layoutItems("equal"), VDMX: "absent" }), "layout");
});

test("an unchecked layout item keeps the level at widths", () => {
  const items = layoutItems("equal");
  delete items.gasp;
  assert.equal(levelOf(items), "widths");
});

test("results read as words with their numbers", () => {
  assert.equal(resultText("differs"), "differs");
  assert.equal(resultText({ result: "subset", missing: 1234 }), "subset, 1,234 missing");
  assert.equal(resultText({ result: "within", tolerance: 2 }), "within 2");
  assert.equal(resultText(undefined), "unchecked");
});

test("a group names the items that are not equal", () => {
  const bounds = ["glyf.xMin", "glyf.yMin", "glyf.xMax", "glyf.yMax"];
  assert.deepEqual(
    groupSummary(bounds, Object.fromEntries(bounds.map((name) => [name, "differs"]))),
    { text: "all differs", differs: true },
  );
  assert.deepEqual(groupSummary(["kern", "GPOS.kern"], { kern: "equal", "GPOS.kern": "differs" }), {
    text: "GPOS.kern differs; 1 equal",
    differs: true,
  });
  assert.deepEqual(groupSummary(["hdmx", "LTSH", "gasp"], { hdmx: "absent", LTSH: "absent", gasp: "equal" }), {
    text: "hdmx, LTSH absent; 1 equal",
    differs: false,
  });
  assert.deepEqual(groupSummary(["cmap"], { cmap: { result: "superset", extra: 8 } }), {
    text: "superset, 8 extra",
    differs: false,
  });
});
