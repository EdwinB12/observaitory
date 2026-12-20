import assert from "node:assert/strict";
import { test } from "node:test";
import { sitemap } from "./sitemap.ts";

test("the sitemap gives each page's full address", () => {
  const text = sitemap(["/", "/platforms/aixiv/"], new URL("https://example.org"));
  assert.ok(text.startsWith('<?xml version="1.0" encoding="UTF-8"?>\n<urlset '));
  assert.deepEqual(
    [...text.matchAll(/<loc>(.*?)<\/loc>/g)].map((m) => m[1]),
    ["https://example.org/", "https://example.org/platforms/aixiv/"],
  );
});
