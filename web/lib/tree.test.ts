import { expect, test } from "vitest";

import { growTree } from "./tree";

test("the tree is always the same", () => {
  expect(growTree()).toEqual(growTree());
});

test("its numbers have one decimal, so every engine writes them equally", () => {
  const { branches, blossoms } = growTree();
  expect(blossoms.length).toBeGreaterThan(0);
  expect(JSON.stringify({ branches, blossoms })).not.toMatch(/\.\d{2}/);
});
