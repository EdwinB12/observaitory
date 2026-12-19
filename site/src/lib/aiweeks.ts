/** The data of "Which AI, over time" (spec.md §8.4). Only runs at build time. */
import { existsSync, readFileSync } from "node:fs";
import { dataKind, loadEvents, loadOverview } from "./data";
import { eventsBetween, type NewsEvent } from "./events";

/** A source's week: contributions, those naming a model, and by company and by model. */
export type SourceWeek = [number, number, number[], number[]];
/** A week across sources: sources counted, contributions naming a model among them, and the
 * average shares by company and by model (null with no source counted). */
export type AllWeek = [number, number, number[] | null, number[] | null];

export interface AiWeeks {
  until: string;
  min: number;
  /** Mondays, UTC. */
  weeks: string[];
  sources: { key: string; name: string }[];
  companies: string[];
  models: [string, string][];
  perSource: Record<string, SourceWeek[]>;
  all: AllWeek[];
  /** AI news within the weeks; not in the file, read from `data/events.yaml`. */
  events: NewsEvent[];
}

/** Written before every build and dev server by `python -m pipeline.search`. */
const FILE = "public/data/ai/weeks.json";

export function loadAiWeeks(): AiWeeks {
  if (dataKind === "example") return exampleWeeks();
  if (!existsSync(FILE))
    throw new Error("No declared-AI file. In site/, run: npm run search");
  const data = JSON.parse(readFileSync(FILE, "utf-8"));
  return { ...data, events: data.weeks.length ? eventsBetween(loadEvents(), data.weeks[0], data.until) : [] };
}

/** Made-up weeks from the example sources, the same on every build. */
function exampleWeeks(): AiWeeks {
  const overview = loadOverview();
  const sources = overview.sources
    .slice(0, 2)
    .map(({ key, name }) => ({ key, name }));
  let seed = 3;
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const weeks: string[] = [];
  const start = Date.UTC(2026, 8, 7);
  for (let i = 0; i < 14; i++)
    weeks.push(new Date(start + i * 7 * 86400000).toISOString().slice(0, 10));
  const perSource: Record<string, SourceWeek[]> = {};
  for (const { key } of sources) {
    perSource[key] = weeks.map((_, i) => {
      const named = 30 + Math.floor(random() * 200);
      const a = Math.floor(named * (0.3 + 0.03 * i) * random() * 1.5);
      const b = Math.floor(named * 0.5 * random());
      return [
        named + 40,
        named,
        [Math.min(a, named), b, Math.floor(named * 0.1)],
        [Math.min(a, named), b],
      ];
    });
  }
  const all: AllWeek[] = weeks.map((_, i) => {
    const rows = sources.map(({ key }) => perSource[key][i]);
    const mean = (j: 2 | 3) =>
      rows[0][j].map(
        (_, x) => rows.reduce((s, r) => s + r[j][x] / r[1], 0) / rows.length,
      );
    return [rows.length, rows.reduce((s, r) => s + r[1], 0), mean(2), mean(3)];
  });
  return {
    until: overview.snapshot,
    min: 20,
    weeks,
    sources,
    companies: ["Company A", "Company B", "Company C"],
    models: [
      ["Model A", "Company A"],
      ["Model B", "Company B"],
    ],
    perSource,
    all,
    events: [],
  };
}
