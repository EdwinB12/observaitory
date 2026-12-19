/** The OEIS strip's data (spec.md §8.4). Only runs at build time. */
import { existsSync, readFileSync } from "node:fs";
import { dataKind, loadOverview } from "./data";

/** A block: its number, sequences with work, of which on two or more sources, contributions,
 * `[source, sequences]` most first, and its most worked-on sequence. Sources are indices. */
export type Block = [number, number, number, number, [number, number][], number];

export interface Strip {
  until: string;
  sources: { key: string; name: string }[];
  block: number;
  /** The highest A-number any source has addressed. */
  last: number;
  sequences: number;
  several: number;
  blocks: Block[];
}

/** Written before every build and dev server by `python -m pipeline.search`. */
const FILE = "public/data/oeis/strip.json";

export function loadStrip(): Strip {
  if (dataKind === "example") return exampleStrip();
  if (!existsSync(FILE)) throw new Error("No OEIS strip files. In site/, run: npm run search");
  return JSON.parse(readFileSync(FILE, "utf-8"));
}

/** Made-up blocks from the example sources, the same on every build. */
function exampleStrip(): Strip {
  const overview = loadOverview();
  const sources = overview.sources.slice(0, 3).map(({ key, name }) => ({ key, name }));
  let seed = 11;
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const blocks: Block[] = [];
  for (let b = 0; b < 360; b++) {
    if (random() < 0.05) continue;
    const n = 1 + Math.floor(random() * random() * 200);
    const several = Math.floor(random() * random() * 5);
    blocks.push([b, n, several, n + Math.floor(random() * n), [[0, n], [1, several]], b * 1000 + Math.floor(random() * 1000)]);
  }
  const sequences = blocks.reduce((a, b) => a + b[1], 0);
  const several = blocks.reduce((a, b) => a + b[2], 0);
  return { until: overview.snapshot, sources, block: 1000, last: 359_999, sequences, several, blocks };
}
