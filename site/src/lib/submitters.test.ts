import assert from "node:assert/strict";
import { test } from "node:test";
import { formatRate, growthRate, newInWeek, platforms } from "./submitters.ts";

test("the growth rate compares with 7 days before, once there were enough", () => {
  const counts = [19, 20, 20, 20, 20, 20, 20, 30, 35];
  assert.equal(growthRate(counts, 6), null); // no day 7 days before
  assert.equal(growthRate(counts, 7), null); // only 19 then
  assert.equal(growthRate(counts, 8), 0.75);
  assert.equal(newInWeek(counts, 8), 15);
  assert.equal(newInWeek(counts, 2), 20);
});

test("platforms come with a count for every day, most submitters first", () => {
  const page = (name: string, contributors: { date: string; count: number }[]) => ({ key: name, name, contributors });
  const found = platforms(
    [
      page("small", [{ date: "2026-12-01", count: 0 }, { date: "2026-12-02", count: 2 }, { date: "2026-12-04", count: 3 }]),
      page("none", []),
      page("large", [{ date: "2026-12-04", count: 50 }, { date: "2026-12-05", count: 60 }]),
    ],
    new Map([["large", "var(--s1)"]]),
    "2026-12-04",
  );
  assert.deepEqual(found.map(({ name, start, counts }) => [name, start, counts]), [
    ["large", "2026-12-04", [50]],
    ["small", "2026-12-02", [2, 2, 3]],
  ]);
});

test("rates are short", () => {
  assert.deepEqual([0.769, 0.0052, 0, 15.18].map(formatRate), ["+77%", "+0.5%", "0%", "+1,518%"]);
});
