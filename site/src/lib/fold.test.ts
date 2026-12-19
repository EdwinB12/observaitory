import assert from "node:assert/strict";
import { test } from "node:test";
import { fold } from "./fold.ts";

// The same cases as in pipeline/tests/test_search.py.
test("text is folded as the pipeline folds it", () => {
  const letters = { ß: "ss", ł: "l" };
  assert.equal(fold("Erdős–Szemerédi", letters), "erdos–szemeredi");
  assert.equal(fold("Łukasiewicz Straße", letters), "lukasiewicz strasse");
  assert.equal(fold("Sum-free sets in 𝔽₂ⁿ and ℝ³", letters), "sum-free sets in f2n and r3");
});
