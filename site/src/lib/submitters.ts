/** The numbers of "Submitters over time" (spec.md §8.4). Runs in the browser and at build time. */
import type { SourcePage } from "./overview.ts";

export interface Platform {
  key: string;
  name: string;
  colour: string;
  /** The first day with a submitter. */
  start: string;
  /** Submitters so far at the end of each day, from `start` to the last day shown. */
  counts: number[];
}

/** Submitters a platform had 7 days earlier, for a growth rate: from fewer, a handful of people
 * would read as explosive growth. */
export const MIN_BASE = 20;

const DAY = 86400000;
export const addDays = (iso: string, n: number): string => new Date(Date.parse(iso) + n * DAY).toISOString().slice(0, 10);
export const daysBetween = (a: string, b: string): number => Math.round((Date.parse(b) - Date.parse(a)) / DAY);

/** Each platform that counts its submitters, the one with the most first. */
export function platforms(pages: Pick<SourcePage, "key" | "name" | "contributors">[], colours: Map<string, string>, until: string): Platform[] {
  return pages
    .map(({ key, name, contributors }) => {
      const days = new Map(contributors.map(({ date, count }) => [date, count]));
      const start = contributors.find(({ count }) => count > 0)?.date ?? until;
      const counts: number[] = [];
      // A day without a count keeps the one before.
      for (let day = start; day <= until; day = addDays(day, 1)) counts.push(days.get(day) ?? counts.at(-1) ?? 0);
      return { key, name, colour: colours.get(name) ?? "var(--ink)", start, counts };
    })
    .filter(({ counts }) => (counts.at(-1) ?? 0) > 0)
    .sort((a, b) => b.counts.at(-1)! - a.counts.at(-1)!);
}

/** New submitters in the 7 days up to day `i`, as a share of those 7 days before, or null when
 * there were too few. */
export function growthRate(counts: number[], i: number): number | null {
  const before = counts[i - 7];
  return before === undefined || counts[i] === undefined || before < MIN_BASE ? null : (counts[i] - before) / before;
}

/** New submitters in the 7 days up to day `i`; before that, all of them are new. */
export const newInWeek = (counts: number[], i: number): number => counts[i] - (counts[i - 7] ?? 0);

/** "+77%", "+0.5%", "0%" */
export const formatRate = (rate: number): string => {
  const p = rate * 100;
  return p === 0 ? "0%" : `${p > 0 ? "+" : "−"}${Math.abs(p) < 9.95 ? Math.abs(p).toFixed(1) : Math.round(Math.abs(p)).toLocaleString("en-GB")}%`;
};
