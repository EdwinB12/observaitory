/** Reads the data of the pages by area (spec.md §8.4). Only runs at build time. */
import { existsSync, readFileSync } from "node:fs";
import { exampleAreas, type Areas } from "./areas";
import { dataKind, loadOverview } from "./data";

/** Written before every build and dev server by `python -m pipeline.search`, one file per field. */
export function loadAreas(field: "mathematics" | "computer-science"): Areas {
  if (dataKind === "example") return exampleAreas(loadOverview().snapshot);
  const file = `public/data/areas/${field}.json`;
  if (!existsSync(file)) throw new Error("No areas file. In site/, run: npm run search");
  return JSON.parse(readFileSync(file, "utf-8"));
}
