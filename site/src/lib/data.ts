/** Picks the data the site is built from. Only runs at build time. */
import { existsSync, readFileSync } from "node:fs";
import exampleData from "../example-data/overview.json";
import type { Overview } from "./overview";

/** Written by `python -m pipeline.run --local`; git ignores it. Relative to `site/`. */
const LOCAL_FILE = "../local-data/aggregates/overview.json";

export interface SiteData {
  /** Anything but official data is labelled on the page. */
  kind: "example" | "local";
  overview: Overview;
}

export function loadData(): SiteData {
  if (process.env.OBSERVAITORY_DATA !== "local") {
    return { kind: "example", overview: exampleData as Overview };
  }
  if (!existsSync(LOCAL_FILE)) {
    throw new Error(
      "No local data yet. In the main folder, run: uv run python -m pipeline.run --source skydex --local",
    );
  }
  return { kind: "local", overview: JSON.parse(readFileSync(LOCAL_FILE, "utf-8")) };
}
