/** Made-up data for layout work. Pages that show it say so. */
import raw from "../example-data/overview.json";
import type { Overview, SourcePage } from "./overview";

export const exampleOverview = {
  ...raw,
  sources: raw.sources.map((s) => ({ ...s, key: s.name.toLowerCase().replace(" ", "-") })),
} as Overview;

/** Source pages worked out from the example totals. Every other source has no extra data. */
export const exampleSourcePages: SourcePage[] = exampleOverview.sources
  .map(({ key, name, field, cumulative }, index): SourcePage => {
    const start = Math.max(0, cumulative.findIndex((n) => n > 0));
    const totals = cumulative.slice(start);
    const dates = exampleOverview.dates.slice(start);
    const total = totals.at(-1)!;
    const rich = index % 2 === 1;
    const newResults = totals.map((n, i) => n - (totals[i - 1] ?? 0));
    const newFollowUps = newResults.map((n, i) => (rich ? Math.round(n * (0.3 + 0.2 * (i % 3))) : 0));
    const followUps = newFollowUps.reduce((a, b) => a + b, 0);
    // Follow-ups count in the total too (spec §5.1).
    let runningFollowUps = 0;
    const withFollowUps = totals.map((n, i) => n + (runningFollowUps += newFollowUps[i]));
    return {
      key,
      name,
      field,
      homepage: "https://example.org/",
      about: "A made-up source, used to work on the layout of this page.",
      counting: "One made-up item is one contribution.",
      licence: null,
      areas: null,
      snapshot: exampleOverview.snapshot,
      fetchedAt: `${exampleOverview.snapshot}T23:59:00Z`,
      dates,
      cumulative: withFollowUps,
      events: [
        ...exampleOverview.events.filter((e) => e.date < dates[0]).slice(-1),
        ...exampleOverview.events.filter((e) => e.date >= dates[0]),
      ],
      newResults,
      newFollowUps,
      withdrawn: rich ? Math.round(total * 0.01) : 0,
      followUps,
      contributors: rich ? totals.map((n, i) => ({ date: dates[i], count: Math.ceil(n ** 0.7) })) : [],
      subfields: rich
        ? [0.45, 0.3, 0.15, 0.1].map((share, i) => ({
            name: `Example category ${i + 1}`,
            count: Math.round(total * share),
          }))
        : [],
      latest: Array.from({ length: Math.min(10, total) }, (_, i) => ({
        title: `Example contribution ${total - i}`,
        url: "https://example.org/",
        date: exampleOverview.snapshot,
        followUps: rich ? i % 3 : 0,
      })),
    };
  })
  .sort((a, b) => b.cumulative.at(-1)! - a.cumulative.at(-1)!);
