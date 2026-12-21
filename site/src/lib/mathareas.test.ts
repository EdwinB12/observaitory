import assert from "node:assert/strict";
import { test } from "node:test";
import { exampleAreas, shade, share } from "./mathareas.ts";

test("tiles are shaded in proportion to their count, up to the largest area", () => {
  assert.equal(shade(0, 1000), 4);
  assert.equal(shade(1000, 1000), 95);
  assert.equal(shade(500, 1000), 50);
  assert.equal(shade(5, 0), 95);
});

test("shares are written as the page shows them", () => {
  assert.equal(share(43, 100), "43%");
  assert.equal(share(61, 1000), "6.1%");
  assert.equal(share(1, 10000), "<0.1%");
});

test("example areas are sorted, most first", () => {
  const counts = exampleAreas("2026-01-01").areas.map((a) => a[2]);
  assert.deepEqual(counts, [...counts].sort((a, b) => b - a));
});
