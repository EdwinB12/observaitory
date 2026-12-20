import assert from "node:assert/strict";
import { test } from "node:test";
import { aiWeeksText, dailyText } from "./descriptions.ts";

const days = ["2026-12-01", "2026-12-02", "2026-12-03"];

test("the daily figure gives its busiest day", () => {
  assert.equal(
    dailyText(days, [2, 1200, 1], true),
    "New contributions, and the follow-ups among them, each day, with a 3-day average, from 1 December 2026 to 3 December 2026. Busiest day: 2 December 2026, with 1,200.",
  );
});

test("the daily figure can speak of steps", () => {
  assert.match(dailyText(days, [2, 3, 1], true, "step"), /^New contributions, and the steps among them, each day/);
});

test("days that tie are not given as the busiest one", () => {
  assert.match(dailyText(days, [2, 2, 1], false), /^New contributions each day.* At most 2 in a day\.$/);
  assert.match(dailyText(days, [0, 0, 0], false), /3 December 2026\.$/);
});

const view = { platform: "Skydex", by: "company" as const, names: ["A", "B", "Other companies"], weeks: days, min: 20 };

test("the AI figure gives the first and last weeks with a share, largest first", () => {
  assert.equal(
    aiWeeksText({ ...view, shares: [[0.2, 0.8, 0], [0.5, 0.5, 0], [0.6, 0.396, 0.004]] }),
    "Weekly share of each company among the AI models named, Skydex, from the week of 1 December 2026 to the week of 3 December 2026. First week: B 80% and A 20%. Last week: A 60%, B 40% and Other companies less than 1%.",
  );
});

test("the AI figure says when there are no lines, or a single week", () => {
  assert.match(aiWeeksText({ ...view, shares: [null, null, null] }), /Skydex\. No week has 20 contributions naming a model, so there are no lines\.$/);
  assert.match(aiWeeksText({ ...view, shares: [null, [1, 0, 0], null] }), /Only the week of 2 December 2026 has enough names: A 100%\.$/);
});
