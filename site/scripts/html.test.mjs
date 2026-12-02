// @ts-check
import assert from "node:assert/strict";
import { test } from "node:test";
import { familyLabel } from "./html.mjs";

test("familyLabel wraps trailing CF in an abbr for Compatifont", () => {
  assert.equal(familyLabel("Arimo CF").toString(), 'Arimo <abbr title="Compatifont">CF</abbr>');
  assert.equal(
    familyLabel("Noto Sans JP CF").toString(),
    'Noto Sans JP <abbr title="Compatifont">CF</abbr>',
  );
});

test("familyLabel leaves names without a trailing CF suffix unchanged and escapes HTML", () => {
  assert.equal(familyLabel("Arial").toString(), "Arial");
  assert.equal(
    familyLabel("A & B CF").toString(),
    'A &amp; B <abbr title="Compatifont">CF</abbr>',
  );
});
