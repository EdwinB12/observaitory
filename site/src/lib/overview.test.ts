import assert from "node:assert/strict";
import { test } from "node:test";
import { behindText, contributionsText } from "./overview.ts";

const snapshot = "2026-12-17";
const behind = (...sources: string[]) => ({ snapshot, behind: { sources, lastRead: "2026-12-18" } });

test("says which platform keeps the figures back", () => {
  assert.equal(
    behindText(behind("Hexagon")),
    "Hexagon was last read on 18 December 2026, so every figure stops on 17 December 2026.",
  );
  assert.match(behindText(behind("Hexagon", "Skydex", "aiXiv"))!, /^Hexagon, Skydex and aiXiv were last read on/);
});

test("counts follow-ups as contributions", () => {
  assert.equal(contributionsText(4, 0), "4 contributions");
  assert.equal(contributionsText(1_204, 1_000), "1,204 contributions, 1,000 of them follow-ups");
  assert.equal(contributionsText(4, 1), "4 contributions, 1 of them a follow-up");
  assert.equal(contributionsText(3, 3), "3 contributions, all follow-ups");
  assert.equal(contributionsText(1, 1), "1 contribution, a follow-up");
});

test("says nothing when every platform is up to date", () => {
  assert.equal(behindText({ snapshot }), null);
});
