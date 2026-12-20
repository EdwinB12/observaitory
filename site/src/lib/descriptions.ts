/** What screen readers are told of the figures (spec.md §8.2). */
import { formatCount, formatDate } from "./overview.ts";

const list = (items: string[]): string => new Intl.ListFormat("en-GB", { type: "conjunction" }).format(items);

/** The daily figure of a platform's page: what it shows, then its busiest day. No total: the bars
 * keep contributions withdrawn since, which the page's own total leaves out. */
export function dailyText(dates: string[], counts: number[], followUps: boolean, word = "follow-up"): string {
  const what = `New contributions${followUps ? `, and the ${word}s among them,` : ""} each day, with a 3-day average, from ${formatDate(dates[0])} to ${formatDate(dates.at(-1)!)}.`;
  const most = Math.max(...counts);
  if (most <= 0) return what;
  const busiest = counts.filter((c) => c === most).length === 1 ? `Busiest day: ${formatDate(dates[counts.indexOf(most)])}, with ${formatCount(most)}.` : `At most ${formatCount(most)} in a day.`;
  return `${what} ${busiest}`;
}

/** "Which model, over time", for the view shown. `shares` has one entry a week, null when too few
 * contributions name a model; each share goes with the name at the same place. */
export function aiWeeksText(view: {
  platform: string;
  by: "company" | "model";
  names: string[];
  weeks: string[];
  shares: (number[] | null)[];
  min: number;
}): string {
  const { platform, by, names, weeks, shares, min } = view;
  const what = `Weekly share of each ${by} among the AI models named, ${platform}`;
  const last = shares.findLastIndex((s) => s !== null);
  if (last < 0) return `${what}. No week has ${min} contributions naming a model, so there are no lines.`;
  const first = shares.findIndex((s) => s !== null);
  const percent = (v: number) => (v < 0.01 ? "less than 1%" : `${Math.round(v * 100)}%`);
  const at = (i: number) =>
    list(
      names
        .map((name, k) => ({ name, share: shares[i]![k] }))
        .filter(({ share }) => share > 0)
        .sort((a, b) => b.share - a.share)
        .map(({ name, share }) => `${name} ${percent(share)}`),
    );
  if (first === last) return `${what}. Only the week of ${formatDate(weeks[last])} has enough names: ${at(last)}.`;
  return `${what}, from the week of ${formatDate(weeks[first])} to the week of ${formatDate(weeks[last])}. First week: ${at(first)}. Last week: ${at(last)}.`;
}

/** "Models and tools named together" (spec.md §8.2, §8.4): what is drawn, and the strongest pairs. */
export function aiPairsText(view: { min: number; models: number; tools: number; pairs: [string, string, number][] }): string {
  const { min, models, tools, pairs } = view;
  const what = `Network of the AI models and tools named in the same contribution, pairs named together at least ${formatCount(min)} ${min === 1 ? "time" : "times"}`;
  if (!pairs.length) return `${what}. No pair is named that often.`;
  const strongest = pairs.slice(0, 3).map(([a, b, n]) => `${a} with ${b}, ${formatCount(n)}`);
  return `${what}: ${formatCount(models)} ${models === 1 ? "model" : "models"}, ${formatCount(tools)} ${tools === 1 ? "tool" : "tools"} and ${formatCount(pairs.length)} ${pairs.length === 1 ? "pair" : "pairs"}. Strongest: ${list(strongest)}.`;
}
