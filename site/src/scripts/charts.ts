/** Draws Figure 1 from the JSON embedded in the page. */
import * as Plot from "@observablehq/plot";
import { formatCount, formatDate, sourceColors, type Overview } from "../lib/overview";
import { EVENT_ROW, eventMarks, placeEvents, TITLES_MIN_WIDTH } from "./events";

const data: Overview = JSON.parse(document.getElementById("overview-data")!.textContent!);
const colors = sourceColors(data);
const style = {
  background: "transparent",
  color: "var(--muted)",
  fontFamily: "var(--f-mono)",
  fontSize: "10.5px",
  overflow: "visible",
};

interface Point {
  date: Date;
  results: number;
  source: string;
  title: string;
}
// A log scale cannot show zero, so days before a source's first result are left out.
const points: Point[] = data.sources.flatMap(({ name, cumulative }) =>
  data.dates.flatMap((day, i) =>
    cumulative[i] > 0
      ? [
          {
            date: new Date(`${day}T00:00:00Z`),
            results: cumulative[i],
            source: name,
            title: `${name}\n${formatDate(day)}\n${formatCount(cumulative[i])} findings`,
          },
        ]
      : [],
  ),
);
const max = Math.max(...points.map((p) => p.results));
const powersOfTen = Array.from({ length: Math.floor(Math.log10(max)) + 1 }, (_, i) => 10 ** i);

const HEIGHT = 410;
const MARGIN = { top: 24, bottom: 34, left: 46 };
const LABEL_GAP = 14;

/** The chart starts at the first day of data, or earlier if an event comes first. */
const firstDay = Math.min(Date.parse(data.dates[0]), ...data.events.map((e) => Date.parse(e.date)));

let scale: "log" | "linear" = "log";
let showEvents = false;

/** End-of-line names, moved down where two would overlap. */
function lineLabels(marginTop: number) {
  const plotHeight = HEIGHT - marginTop - MARGIN.bottom;
  const last = data.sources
    .filter((s) => s.cumulative.at(-1)! > 0)
    .map((s) => ({ name: s.name, results: s.cumulative.at(-1)! }))
    .sort((a, b) => b.results - a.results);
  let previous = -Infinity;
  return last.map(({ name, results }) => {
    const share = scale === "log" ? Math.log10(results) / Math.log10(max) : results / max;
    const y = plotHeight * (1 - share);
    const placed = Math.max(y, previous + LABEL_GAP);
    previous = placed;
    return Plot.text([name], {
      x: new Date(`${data.dates.at(-1)}T00:00:00Z`),
      y: results,
      text: [name],
      textAnchor: "start",
      dx: 8,
      dy: placed - y,
      fill: colors.get(name),
    });
  });
}


function drawGrowth(box: HTMLElement): void {
  const width = box.clientWidth;
  const longestName = Math.max(...data.sources.map((s) => s.name.length));
  const marginRight = longestName * 6.5 + 12;
  const withTitles = width >= TITLES_MIN_WIDTH;
  const start = showEvents ? firstDay : Date.parse(data.dates[0]);
  const end = Date.parse(data.dates.at(-1)!);
  const plotWidth = width - MARGIN.left - marginRight;
  const events = showEvents ? placeEvents(data.events, start, end, plotWidth, withTitles) : [];
  const eventRows = Math.max(0, ...events.map((e) => e.row + 1));
  const marginTop = withTitles ? MARGIN.top : MARGIN.top + eventRows * EVENT_ROW;
  document.getElementById("events")?.classList.toggle("on-chart", withTitles);
  const plot = Plot.plot({
    width,
    height: HEIGHT,
    marginTop,
    marginBottom: MARGIN.bottom,
    marginLeft: MARGIN.left,
    marginRight,
    style,
    x: {
      type: "utc",
      label: null,
      ticks: width < 520 ? 3 : 8,
      domain: [
        new Date(showEvents ? firstDay : Date.parse(data.dates[0])),
        new Date(data.dates.at(-1)!),
      ],
    },
    y: {
      type: scale,
      domain: [scale === "log" ? 1 : 0, max],
      ticks: scale === "log" ? powersOfTen : 6,
      tickFormat: formatCount,
      grid: true,
      label: "Findings",
    },
    marks: [
      ...eventMarks(events, withTitles),
      Plot.lineY(points, {
        x: "date",
        y: "results",
        z: "source",
        stroke: (p: Point) => colors.get(p.source),
        strokeWidth: 2.2,
      }),
      ...lineLabels(marginTop),
      Plot.dot(points, Plot.pointer({ x: "date", y: "results", r: 3.5, fill: "var(--text)" })),
      Plot.tip(
        points,
        Plot.pointer({ x: "date", y: "results", title: "title", fill: "var(--card)", stroke: "var(--ink)" }),
      ),
    ],
  });
  // The list holds the same links for keyboards and screen readers.
  plot.querySelectorAll("a").forEach((link) => link.setAttribute("tabindex", "-1"));
  box.replaceChildren(plot);
}

const growth = document.getElementById("growth")!;
const buttons = document.querySelectorAll<HTMLButtonElement>("[data-scale]");
buttons.forEach((button) =>
  button.addEventListener("click", () => {
    scale = button.dataset.scale === "linear" ? "linear" : "log";
    buttons.forEach((b) => b.setAttribute("aria-pressed", String(b === button)));
    drawGrowth(growth);
  }),
);

const eventsButton = document.getElementById("events-switch");
eventsButton?.addEventListener("click", () => {
  showEvents = !showEvents;
  eventsButton.setAttribute("aria-pressed", String(showEvents));
  document.getElementById("events")!.hidden = !showEvents;
  drawGrowth(growth);
});

let lastWidth = 0;
new ResizeObserver(() => {
  if (growth.clientWidth === lastWidth) return;
  lastWidth = growth.clientWidth;
  drawGrowth(growth);
}).observe(growth);
