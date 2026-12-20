/** Reads the data of "Models and tools named together" (spec.md §8.4). Only runs at build time. */
import { existsSync, readFileSync } from "node:fs";
import { examplePairs, type AiPairs } from "./aipairs";
import { dataKind } from "./data";

/** Written before every build and dev server by `python -m pipeline.search`. */
const FILE = "public/data/ai/pairs.json";

export function loadAiPairs(): AiPairs {
  if (dataKind === "example") return examplePairs();
  if (!existsSync(FILE)) throw new Error("No AI pairs file. In site/, run: npm run search");
  return JSON.parse(readFileSync(FILE, "utf-8"));
}
