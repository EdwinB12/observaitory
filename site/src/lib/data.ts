/** Picks the data the site is built from. Only runs at build time. */
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { exampleOverview, exampleSourcePages } from "./example";
import type { Overview, SourcePage } from "./overview";

/** Written by `python -m pipeline.run --local`; git ignores it. Relative to `site/`. */
const LOCAL_FOLDER = "../local-data/aggregates";

/** Anything but official data is labelled on every page. */
export const dataKind: "example" | "local" =
  process.env.OBSERVAITORY_DATA === "local" ? "local" : "example";

const read = (file: string) => JSON.parse(readFileSync(`${LOCAL_FOLDER}/${file}`, "utf-8"));

function checkLocalData(): void {
  if (!existsSync(`${LOCAL_FOLDER}/sources`)) {
    throw new Error(
      "No local data yet. In the main folder, run: uv run python -m pipeline.run --source skydex --local",
    );
  }
}

export function loadOverview(): Overview {
  if (dataKind === "example") return exampleOverview;
  checkLocalData();
  return read("overview.json");
}

/** Every source, the one with the most results first. */
export function loadSourcePages(): SourcePage[] {
  if (dataKind === "example") return exampleSourcePages;
  checkLocalData();
  return readdirSync(`${LOCAL_FOLDER}/sources`)
    .map((file): SourcePage => read(`sources/${file}`))
    .sort((a, b) => b.cumulative.at(-1)! - a.cumulative.at(-1)!);
}
