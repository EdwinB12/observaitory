/** Picks the data the site is built from. Only runs at build time. */
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { exampleOverview, exampleSourcePages } from "./example";
import type { Overview, SourcePage } from "./overview";

/** Folders of aggregates, relative to `site/`. */
const FOLDERS = {
  /** Written by `update.yml` and committed. */
  official: "../data/aggregates",
  /** Written by `python -m pipeline.run --local`; git ignores it. */
  local: "../local-data/aggregates",
};

/**
 * Official data unless OBSERVAITORY_DATA asks for `example` or `local`, or no official
 * snapshot exists yet. Anything but official data is labelled on every page.
 */
export const dataKind: "official" | "example" | "local" =
  process.env.OBSERVAITORY_DATA === "local"
    ? "local"
    : process.env.OBSERVAITORY_DATA !== "example" && existsSync(`${FOLDERS.official}/overview.json`)
      ? "official"
      : "example";

const read = (file: string) =>
  JSON.parse(readFileSync(`${FOLDERS[dataKind as "official" | "local"]}/${file}`, "utf-8"));

function checkLocalData(): void {
  if (dataKind === "local" && !existsSync(`${FOLDERS.local}/sources`)) {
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
  return readdirSync(`${FOLDERS[dataKind]}/sources`)
    .map((file): SourcePage => read(`sources/${file}`))
    .sort((a, b) => b.cumulative.at(-1)! - a.cumulative.at(-1)!);
}
