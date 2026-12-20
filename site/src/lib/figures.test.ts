import assert from "node:assert/strict";
import { test } from "node:test";
import { CONTRIBUTION_BINS, contributionColour, contributionsOn } from "./figures.ts";

test("a problem's contributions are added over platforms, steps included", () => {
  assert.equal(contributionsOn([[6, 390, 388], [2, 1, 0]]), 391);
});

test("every number of contributions has one colour, and the ranges leave no gap", () => {
  CONTRIBUTION_BINS.slice(1).forEach(([from], i) => assert.equal(from, CONTRIBUTION_BINS[i][1] + 1));
  assert.equal(contributionColour(1), CONTRIBUTION_BINS[0][2]);
  assert.equal(contributionColour(20), CONTRIBUTION_BINS[2][2]);
  assert.equal(contributionColour(4624), CONTRIBUTION_BINS[4][2]);
});
