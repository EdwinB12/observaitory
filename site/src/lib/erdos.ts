/** The Erdős board's data (spec.md §8.4). Only runs at build time. */
import { existsSync, readFileSync } from "node:fs";
import { dataKind, loadOverview } from "./data";

/** A problem: its number, the day of its earliest work, and per source
 * `[source, contributions, of which follow-ups]`, most first. Sources are indices. */
export type Problem = [number, string, [number, number, number][]];

export interface Board {
  until: string;
  /** `steps`: its follow-ups are the steps of a proof. */
  sources: { key: string; name: string; steps?: boolean }[];
  /** The highest problem number any source has addressed. */
  last: number;
  problems: Problem[];
}

/** Written before every build and dev server by `python -m pipeline.search`. */
const FILE = "public/data/erdos/board.json";

export function loadBoard(): Board {
  if (dataKind === "example") return exampleBoard();
  if (!existsSync(FILE)) {
    throw new Error("No Erdős board files. In site/, run: npm run search");
  }
  return JSON.parse(readFileSync(FILE, "utf-8"));
}

/** Made-up squares from the example sources, the same on every build. */
function exampleBoard(): Board {
  const overview = loadOverview();
  const sources = overview.sources.slice(0, 4).map(({ key, name }) => ({ key, name }));
  let seed = 7;
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const problems: Problem[] = [];
  for (let n = 1; n <= 640; n++) {
    if (random() < 0.3) continue;
    const on = sources.map((_, i) => i).filter((i) => i === 0 || random() < 0.25);
    const counts = on.map((i): [number, number, number] => {
      const c = 1 + Math.floor(random() * 12);
      return [i, c, Math.floor(c * random() * 0.6)];
    });
    const day = overview.dates[Math.floor(random() * overview.dates.length)];
    problems.push([n, day, counts.sort((a, b) => b[1] - a[1])]);
  }
  return { until: overview.snapshot, sources, last: 640, problems };
}
