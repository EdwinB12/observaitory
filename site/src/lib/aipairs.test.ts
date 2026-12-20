import assert from "node:assert/strict";
import { test } from "node:test";
import { companies, examplePairs, layout, minimum, position, shortName } from "./aipairs.ts";
import { aiPairsText } from "./descriptions.ts";

test("the slider goes from 1 to a quarter of the strongest pair, in round numbers", () => {
  assert.equal(minimum(0, 17000), 1);
  assert.equal(minimum(100, 17000), 4000);
  for (let p = 1; p <= 100; p++) assert.ok(minimum(p, 17000) >= minimum(p - 1, 17000));
  assert.equal(minimum(position(100, 17000), 17000), 100);
  assert.equal(minimum(50, 2), 1); // a tiny network still works
});

test("a name without a version is drawn without the words", () => {
  assert.equal(shortName("Claude Opus, version not stated"), "Claude Opus");
  assert.equal(shortName("Claude Opus 5.5"), "Claude Opus 5.5");
});

test("the example links only models and tools it has", () => {
  const data = examplePairs();
  for (const [a, b] of data.links) assert.ok(a < data.nodes.length && b < data.nodes.length && a !== b);
});

test("the figure's description names the strongest pairs", () => {
  assert.equal(
    aiPairsText({ min: 100, models: 2, tools: 1, pairs: [["A", "B", 1500], ["A", "C", 200]] }),
    "Network of the AI models and tools named in the same contribution, pairs named together at least 100 times: 2 models, 1 tool and 2 pairs. Strongest: A with B, 1,500 and A with C, 200.",
  );
  assert.equal(
    aiPairsText({ min: 1, models: 0, tools: 0, pairs: [] }),
    "Network of the AI models and tools named in the same contribution, pairs named together at least 1 time. No pair is named that often.",
  );
});

test("the layout is the same every time, and stays in its box", () => {
  const data = examplePairs();
  const one = layout(data, 50, 900, 640, false);
  const two = layout(data, 50, 900, 640, false);
  assert.deepEqual(one.placed.map((p) => [p.x, p.y]), two.placed.map((p) => [p.x, p.y]));
  assert.equal(one.links.length, data.links.filter(([, , n]) => n >= 50).length);
  for (const p of one.placed) assert.ok(p.x >= 0 && p.x <= 900 && p.y >= 0 && p.y <= 640);
  assert.equal(layout(data, 100000, 900, 640, false).placed.length, 0);
});

test("companies beyond the largest share one quiet colour", () => {
  const { names, colour } = companies(examplePairs(), 2);
  assert.deepEqual(names, ["Company A", "Company B", "Other companies"]);
  assert.equal(colour("Company C"), "var(--muted)");
});
