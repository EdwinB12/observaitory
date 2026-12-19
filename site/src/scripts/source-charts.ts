/** Draws the figures of a source's page from the JSON embedded in it. */
import * as Plot from "@observablehq/plot";
import { formatCount, formatDate, plural, threeDayAverage, type SourcePage } from "../lib/overview";

const page: SourcePage = JSON.parse(document.getElementById("source-data")!.textContent!);
const style = {
  background: "transparent",
  color: "var(--muted)",
  fontFamily: "var(--f-mono)",
  fontSize: "10.5px",
  overflow: "visible",
};
const tip = { fill: "var(--card)", stroke: "var(--ink)" };
const DAY = 86_400_000;
const noon = (day: string) => new Date(`${day}T12:00:00Z`);
const shift = (date: Date, days: number) => new Date(date.getTime() + days * DAY);

interface Panel {
  label: string;
  one: string;
  many: string;
  values: number[];
  color: string;
  height: number;
}
// The figure keeps the same height (#daily's min-height) with or without follow-ups.
const panels: Panel[] = [
  {
    label: "Findings",
    one: "finding",
    many: "findings",
    values: page.newResults,
    color: "var(--ink)",
    height: page.followUps > 0 ? 240 : 400,
  },
];
if (page.followUps > 0) {
  panels.push({
    label: "Follow-ups",
    one: "follow-up",
    many: "follow-ups",
    values: page.newFollowUps,
    color: "var(--teal)",
    height: 160,
  });
}

/** Days to label: every day if there is room, otherwise evenly spread. */
function dayTicks(width: number): Date[] {
  const step = Math.ceil(page.dates.length / Math.max(2, Math.floor(width / 90)));
  return page.dates.filter((_, i) => i % step === 0).map(noon);
}
const dayLabel = (date: Date) =>
  date.toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });

function drawPanel({ label, one, many, values, color, height }: Panel, width: number) {
  const averages = threeDayAverage(values);
  const days = page.dates.map((day, i) => ({
    date: noon(day),
    count: values[i],
    average: averages[i],
    title:
      `${formatDate(day)}\n${plural(values[i], one, many)}` +
      (averages[i] === null ? "" : `\n3-day average: ${formatCount(Math.round(averages[i]!))}`),
  }));
  return Plot.plot({
    width,
    height,
    marginLeft: 46,
    marginRight: 8,
    marginTop: 28,
    marginBottom: 26,
    style,
    x: {
      type: "utc",
      label: null,
      domain: [shift(days[0].date, -0.5), shift(days.at(-1)!.date, 0.5)],
      ticks: dayTicks(width),
      tickFormat: dayLabel,
    },
    y: { label, grid: true, nice: true, ticks: height > 200 ? 5 : 3, tickFormat: formatCount },
    marks: [
      Plot.rectY(days, {
        x1: (d) => shift(d.date, -0.36),
        x2: (d) => shift(d.date, 0.36),
        y: "count",
        fill: color,
        fillOpacity: 0.55,
      }),
      Plot.lineY(days.filter((d) => d.average !== null), {
        x: "date",
        y: "average",
        stroke: "var(--gold)",
        strokeWidth: 2.2,
      }),
      Plot.tip(days, Plot.pointerX({ x: "date", y: "count", title: "title", ...tip })),
    ],
  });
}

function drawContributors(width: number, height: number) {
  const points = page.contributors.map(({ date, count }) => ({
    date: noon(date),
    count,
    title: `${formatDate(date)}\n${plural(count, "contributor")}`,
  }));
  return Plot.plot({
    width,
    height: Math.max(220, height),
    marginLeft: 40,
    marginRight: 14,
    marginTop: 28,
    marginBottom: 26,
    style,
    x: {
      type: "utc",
      label: null,
      // Contributors can start later than findings: label only the days the line covers.
      ticks: dayTicks(width).filter((day) => day >= points[0].date),
      tickFormat: dayLabel,
    },
    y: { label: "Contributors", grid: true, zero: true, nice: true, ticks: 4, tickFormat: formatCount },
    marks: [
      Plot.lineY(points, { x: "date", y: "count", stroke: "var(--ink)", strokeWidth: 2.2 }),
      Plot.dot(points.slice(-1), { x: "date", y: "count", r: 3.5, fill: "var(--ink)" }),
      Plot.tip(points, Plot.pointerX({ x: "date", y: "count", title: "title", ...tip })),
    ],
  });
}

/**
 * Draws now, and again when the box changes size. The box is emptied first, so its
 * height is the room the layout gives it (as beside a long list of areas), not the
 * height of the last drawing.
 */
function keepDrawn(id: string, draw: (width: number, height: number) => Element[]): void {
  const box = document.getElementById(id);
  if (!box) return;
  let last = "";
  new ResizeObserver(() => {
    const size = `${box.clientWidth}x${box.clientHeight}`;
    if (size === last) return;
    box.replaceChildren();
    box.replaceChildren(...draw(box.clientWidth, box.clientHeight));
    last = `${box.clientWidth}x${box.clientHeight}`;
  }).observe(box);
}
keepDrawn("daily", (width) => panels.map((panel) => drawPanel(panel, width)));
keepDrawn("contributors", (width, height) => [drawContributors(width, height)]);
