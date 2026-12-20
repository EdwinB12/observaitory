import assert from "node:assert/strict";
import { test } from "node:test";
import { behindText } from "./overview.ts";

const snapshot = "2026-12-17";
const behind = (...sources: string[]) => ({ snapshot, behind: { sources, lastRead: "2026-12-18" } });

test("says which platform keeps the figures back", () => {
  assert.equal(
    behindText(behind("Hexagon")),
    "Hexagon was last read on 18 December 2026, so every figure stops on 17 December 2026.",
  );
  assert.match(behindText(behind("Hexagon", "Skydex", "aiXiv"))!, /^Hexagon, Skydex and aiXiv were last read on/);
});

test("says nothing when every platform is up to date", () => {
  assert.equal(behindText({ snapshot }), null);
});
