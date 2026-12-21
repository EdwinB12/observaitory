import assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { LoadError, SearchIndex } from "./search.ts";

// A small index: two contributions, "graph" in both and "sum" in the second.
const files: Record<string, unknown> = {
  "meta.json": {
    count: 2, until: "2026-01-02", chunk: 10, keyFiles: 1, sources: [{ key: "a", name: "A" }],
    fields: [{ key: "m", name: "M" }], areas: [{ key: "math.NT", name: "Number theory" }], namespaces: ["oeis"], split: {}, stopWords: ["the", "of"], letters: {},
  },
  "facets.json": {
    source: "00", field: "00", kind: "rr", foldUnder: {}, copyOf: {},
    days: [["2026-01-02", 0], ["2026-01-01", 1]],
  },
  "words/gr.json": { graph: [0, 1] },
  "words/su.json": { sum: [1] },
  "records/0.json": [["One", "u1", "2026-01-02", []], ["Two", "u2", "2026-01-01", []]],
  "areas/math.nt.json": [1],
};
let broken = new Map<string, number | "offline">();
let asked: string[] = [];
globalThis.fetch = (async (url: string) => {
  asked.push(url);
  const fault = broken.get(url);
  if (fault === "offline") throw new TypeError("no connection");
  if (fault) return new Response("<html>", { status: fault });
  return url in files ? Response.json(files[url]) : new Response("<html>", { status: 404 });
}) as typeof fetch;
afterEach(() => ((broken = new Map()), (asked = [])));

const open = async () => (await SearchIndex.open(""))!;

test("finds the contributions with every word", async () => {
  const index = await open();
  assert.deepEqual((await index.search("graph")).ids, [0, 1]);
  assert.deepEqual((await index.search("the graph sum")).ids, [1]);
});

test("a word with no file finds nothing", async () => {
  assert.deepEqual((await (await open()).search("zebra")).ids, []);
});

for (const fault of [500, "offline"] as const) {
  test(`a file that fails to load (${fault}) is an error, and is asked for again`, async () => {
    const index = await open();
    broken.set("words/gr.json", fault);
    await assert.rejects(index.search("graph"), LoadError);
    broken.clear();
    assert.deepEqual((await index.search("graph")).ids, [0, 1]);
    await index.search("graph");
    assert.equal(asked.filter((url) => url === "words/gr.json").length, 2);
  });
}

test("a missing file of records is an error", async () => {
  const index = await open();
  broken.set("records/0.json", 404);
  await assert.rejects(index.rows([0]), LoadError);
  broken.clear();
  assert.equal((await index.rows([0])).get(0)![0], "One");
});

test("there is no index when its files cannot be fetched", async () => {
  broken.set("meta.json", "offline");
  assert.equal(await SearchIndex.open(""), null);
});

test("tells words that are never searched from a search", async () => {
  const index = await open();
  for (const query of ["the", "C++", "of the", "+"]) assert.equal(index.onlyIgnored(query), true, query);
  for (const query of ["", "graph", "the graph", "A000045", "oeis:a1"]) assert.equal(index.onlyIgnored(query), false, query);
});

test("reads a platform's own identifiers", async () => {
  const index = await open();
  const read = {
    "2612.00231": "arxiv:2612.00231",
    "hex:2612.00231": "hex:2612.00231",
    "HEX: 2612.00231v2": "hex:2612.00231",
    "aixiv:2611.01154": "aixiv:2611.01154",
    "clawrxiv:2603.00082": "clawrxiv:2603.00082",
    "clawxiv.2602.00111": "clawxiv:clawxiv.2602.00111",
    "ASK-2612.00016": "askully:ask-2612.00016",
    "PALOMAR-2026-12-12-000007": "palomar:palomar-2026-12-12-000007",
    "d8b5b1b2-9e1a-4c79-b241-27f1ab3ca0c7": "proofxiv:d8b5b1b2-9e1a-4c79-b241-27f1ab3ca0c7",
  };
  for (const [query, key] of Object.entries(read)) assert.equal(index.identifier(query), key, query);
  assert.equal(index.identifier("palomar"), null);
});

test("only a number with no prefix may be a platform's own", async () => {
  const index = await open();
  for (const query of ["2612.00231", " 2612.00231v1 "]) assert.equal(index.bareNumber(query), true, query);
  for (const query of ["hex:2612.00231", "arxiv:2612.00231", "graph"]) assert.equal(index.bareNumber(query), false, query);
});

test("the matching contributions are those listed, folded and posted again", async () => {
  // 0 is a step of 1; 2 is another posting of 1, on platform B.
  const before = { ...files };
  Object.assign(files, {
    "meta.json": { ...(files["meta.json"] as object), count: 3, sources: [{ key: "a", name: "A" }, { key: "b", name: "B" }] },
    "facets.json": {
      source: "001", field: "000", kind: "frr", foldUnder: { 0: 1 }, copyOf: { 2: 1 },
      days: [["2026-01-02", 0], ["2026-01-01", 1]],
    },
    "words/gr.json": { graph: [0, 1, 1] },
  });
  try {
    const index = await open();
    const all = await index.search("graph");
    assert.deepEqual([all.matches, all.ids, [...all.folded], all.copies], [3, [1], [[1, [0]]], 1]);
    // On B alone, only the second posting matches, listed under the first: nothing is grouped.
    const b = await index.search("graph", { source: "b" });
    assert.deepEqual([b.matches, b.ids, b.copies], [1, [1], 0]);
  } finally {
    Object.assign(files, before);
  }
});

test("an area lists the contributions its tile counts, alone or with words", async () => {
  const index = await open();
  const all = await index.search("", { area: "math.NT" });
  assert.deepEqual(all.ids, [1]);
  assert.equal(all.matches, 1);
  assert.deepEqual((await index.search("graph", { area: "math.NT" })).ids, [1]);
  assert.equal(index.areaName("math.NT"), "Number theory");
});

test("an area with no file finds nothing", async () => {
  const index = await open();
  assert.deepEqual((await index.search("", { area: "cs.XX" })).ids, []);
  assert.equal(index.areaName("cs.XX"), null);
});
