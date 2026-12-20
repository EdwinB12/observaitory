import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";
import { embed } from "./embed.ts";

test("embedded data cannot end its script, and reads back unchanged", () => {
  const data = { title: "If a </script> <!-- <script> then b < c & \"d\"" };
  assert.ok(!embed(data).includes("<"));
  assert.deepEqual(JSON.parse(embed(data)), data);
});

test("no page puts plain JSON in its HTML", () => {
  const src = new URL("../", import.meta.url);
  const pages = readdirSync(src, { recursive: true, encoding: "utf8" }).filter((file) => file.endsWith(".astro"));
  assert.ok(pages.length > 5);
  for (const file of pages) assert.doesNotMatch(readFileSync(new URL(encodeURI(file), src), "utf8"), /set:html=\{JSON\.stringify/, file);
});
