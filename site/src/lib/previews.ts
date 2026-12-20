/** Link preview descriptions (spec.md §8.2.1), written from the data the page shows. */
import { dataKind } from "./data";
import { formatChange, formatCount, formatDate, growth, type Overview, type SourcePage } from "./overview";

/** Numbers that are not official say so, as on the page. */
const label = (text: string) =>
  dataKind === "example" ? `Example data. ${text}` : dataKind === "local" ? `Local test. ${text}` : text;

export const sourceDescription = (page: SourcePage): string => {
  const total = page.cumulative.at(-1) ?? 0;
  return label(
    `${formatCount(total)} ${total === 1 ? "contribution" : "contributions"} up to ${formatDate(page.snapshot)}; ` +
      `${formatChange(growth(page.cumulative, 7))} in 7 days.`,
  );
};

export const overviewDescription = (data: Overview): string =>
  label(
    `Daily statistics on what ${data.sources.length} AI-assisted research platforms publish, ` +
      `from mathematics to astronomy. Data up to ${formatDate(data.dates.at(-1)!)}.`,
  );

export const sourcesDescription = (pages: SourcePage[]): string =>
  label(
    `The ${pages.length} AI-assisted research platforms the observAItory tracks, and what each counts as a contribution. ` +
      `Data up to ${formatDate(pages.map((p) => p.snapshot).sort().at(-1)!)}.`,
  );
