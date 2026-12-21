/** Reads the data of "Mathematics, by area" (spec.md §8.4). Only runs at build time. */
import { existsSync, readFileSync } from "node:fs";
import { dataKind, loadOverview } from "./data";
import { exampleAreas, type MathAreas } from "./mathareas";

/** Written before every build and dev server by `python -m pipeline.search`. */
const FILE = "public/data/math/areas.json";

export function loadMathAreas(): MathAreas {
  if (dataKind === "example") return exampleAreas(loadOverview().snapshot);
  if (!existsSync(FILE)) throw new Error("No mathematics areas file. In site/, run: npm run search");
  return JSON.parse(readFileSync(FILE, "utf-8"));
}
