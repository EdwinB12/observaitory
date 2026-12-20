/** The data of "Which model, over time" (spec.md §8.4). Only runs at build time. */
import { existsSync, readFileSync } from "node:fs";
import { dataKind, loadEvents, loadOverview } from "./data";
import { eventsBetween, type NewsEvent } from "./events";

/** A week: contributions, those naming a model, and the names given by company and by model. The
 * last counts are for what the lines leave out, so shares of the names add up to 100%. */
export type Week = [number, number, number[], number[]];

export interface AiWeeks {
  until: string;
  min: number;
  /** Mondays, UTC. */
  weeks: string[];
  sources: { key: string; name: string }[];
  companies: string[];
  models: [string, string][];
  perSource: Record<string, Week[]>;
  /** Every source together. */
  all: Week[];
  /** AI events within the weeks; not in the file, read from `data/events.yaml`. */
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
  const perSource: Record<string, Week[]> = {};
  for (const { key } of sources) {
    perSource[key] = weeks.map((_, i) => {
      const named = 30 + Math.floor(random() * 200);
      const a = Math.floor(named * (0.3 + 0.03 * i) * random() * 1.5);
      const b = Math.floor(named * 0.5 * random());
      return [
        named + 40,
        named,
        [Math.min(a, named), b, Math.floor(named * 0.1), 3],
        [Math.min(a, named), b, Math.floor(named * 0.1), 3],
      ];
    });
  }
  const all = weeks.map((_, i): Week => {
    const rows = sources.map(({ key }) => perSource[key][i]);
    const add = (j: 2 | 3) => rows[0][j].map((_, x) => rows.reduce((s, r) => s + r[j][x], 0));
    const sum = (j: 0 | 1) => rows.reduce((s, r) => s + r[j], 0);
    return [sum(0), sum(1), add(2), add(3)];
  });
  return {
    until: overview.snapshot,
    min: 20,
    weeks,
    sources,
    companies: ["Company A", "Company B", "Company C", "Other companies"],
    models: [
      ["Model A", "Company A"],
      ["Model B", "Company B"],
      ["Version not stated", ""],
      ["Other models", ""],
    ],
    perSource,
    all,
    events: [],
  };
}
