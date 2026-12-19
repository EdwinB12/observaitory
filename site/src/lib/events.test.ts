import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { eventsBetween, eventsForSource, parseEvents } from "./events.ts";

const entry = (date: string, title: string, kind = "model") =>
  `- date: ${date}\n  kind: ${kind}\n  title: ${title}\n  url: https://example.org/\n`;
const titles = (events: { title: string }[]) => events.map((e) => e.title);
const events = parseEvents(
  entry("2026-01-04", "After") +
    entry("2025-11-01", "Long before") +
    entry("2025-12-01", "Just before") +
    entry("2026-01-01", "First day") +
    entry("2026-01-03", "Last day"),
);

test("events are read oldest first", () => {
  assert.deepEqual(titles(events), ["Long before", "Just before", "First day", "Last day", "After"]);
  assert.equal(events[0].date, "2025-11-01");
  assert.deepEqual(parseEvents(""), []);
});

test("a mistake in the file is refused", () => {
  assert.throws(() => parseEvents(entry("2026-01-01", "A", "rumour")), /unknown kind/);
  assert.throws(() => parseEvents(entry("2026-02-30", "A")), /not a date/);
  assert.throws(() => parseEvents("- date: 2026-01-01\n  kind: model\n  title: A\n"), /needs a title and a url/);
});

test("events after the last day are left out", () => {
  assert.deepEqual(titles(eventsBetween(events, null, "2026-01-03")), [
    "Long before",
    "Just before",
    "First day",
    "Last day",
  ]);
  assert.deepEqual(titles(eventsBetween(events, "2026-01-02", "2026-01-03")), ["Last day"]);
});

test("a source's page has its events and the one before", () => {
  assert.deepEqual(titles(eventsForSource(events, "2026-01-01", "2026-01-03")), ["Just before", "First day", "Last day"]);
  assert.deepEqual(eventsForSource(events.slice(4), "2026-01-01", "2026-01-03"), []);
});

test("the real list can be read", () => {
  const path = new URL("../../../data/events.yaml", import.meta.url);
  assert.ok(parseEvents(readFileSync(path, "utf-8")).length > 0);
});
