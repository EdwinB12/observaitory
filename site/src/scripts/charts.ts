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
            title: `${name}\n${formatDate(day)}\n${formatCount(cumulative[i])} contributions`,
          },
        ]
      : [],
  ),
);
const max = Math.max(...points.map((p) => p.results));
const powersOfTen = Array.from({ length: Math.floor(Math.log10(max)) + 1 }, (_, i) => 10 ** i);

const HEIGHT = 410;
const MARGIN = { top: 24, bottom: 34, left: 46 };
/** The least distance between two line names, in pixels. */
const LABEL_GAP = 15;
const SVG = "http://www.w3.org/2000/svg";
/** Below this width, names at the line ends squeeze the lines: a key under the figure names them. */
const NAMES_MIN_WIDTH = 560;

/** The chart starts at the first day of data, or earlier if an event comes first. */
const firstDay = Math.min(Date.parse(data.dates[0]), ...data.events.map((e) => Date.parse(e.date)));

let scale: "log" | "linear" = "log";
let showEvents = false;

/**
 * Names each line at its end. Names that would overlap are spread apart, up or down, and a
 * short leader joins a moved name to its line.
 */
function nameLines(plot: SVGSVGElement & Plot.Plot, marginTop: number): void {
  const x = plot.scale("x")!.apply(new Date(`${data.dates.at(-1)}T00:00:00Z`)) as number;
  const y = plot.scale("y")!;
  const labels = data.sources
    .filter((s) => s.cumulative.at(-1)! > 0)
    .map((s) => ({ name: s.name, end: y.apply(s.cumulative.at(-1)!) as number, at: 0 }))
    .sort((a, b) => a.end - b.end);
  let previous = -Infinity;
  for (const label of labels) previous = label.at = Math.max(label.end, previous + LABEL_GAP);
  let next = HEIGHT - MARGIN.bottom + LABEL_GAP;
  for (const label of labels.toReversed()) next = label.at = Math.min(label.at, next - LABEL_GAP);
  let above = marginTop - LABEL_GAP;
  for (const label of labels) above = label.at = Math.max(label.at, above + LABEL_GAP);

  const group = document.createElementNS(SVG, "g");
  group.setAttribute("text-anchor", "start");
  for (const { name, end, at } of labels) {
    const color = colors.get(name)!;
    if (Math.abs(at - end) > 2) {
      const leader = document.createElementNS(SVG, "path");
      leader.setAttribute("d", `M${x + 3},${end} L${x + 9},${at}`);
      leader.setAttribute("stroke", color);
      leader.setAttribute("fill", "none");
      group.append(leader);
    }
    const text = document.createElementNS(SVG, "text");
    text.setAttribute("x", String(x + 12));
    text.setAttribute("y", String(at));
    text.setAttribute("dy", "0.32em");
    text.setAttribute("fill", color);
    text.textContent = name;
    group.append(text);
  }
  plot.append(group);
}

/** The names of the lines, largest source first, in a key under the figure. */
function lineKey(): HTMLElement {
  const key = document.createElement("ul");
  key.className = "key";
  for (const { name } of data.sources.toSorted((a, b) => b.cumulative.at(-1)! - a.cumulative.at(-1)!)) {
    const item = document.createElement("li");
    const swatch = document.createElement("i");
    swatch.style.background = colors.get(name)!;
    item.append(swatch, name);
    key.append(item);
  }
  return key;
}

function drawGrowth(box: HTMLElement): void {
  const width = box.clientWidth;
  const withNames = width >= NAMES_MIN_WIDTH;
  const longestName = Math.max(...data.sources.map((s) => s.name.length));
  const marginRight = withNames ? longestName * 6.5 + 18 : 12;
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
      label: "Contributions",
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
      Plot.dot(points, Plot.pointer({ x: "date", y: "results", r: 3.5, fill: "var(--text)" })),
      Plot.tip(
        points,
        Plot.pointer({ x: "date", y: "results", title: "title", fill: "var(--card)", stroke: "var(--ink)" }),
      ),
    ],
  });
  // The list holds the same links for keyboards and screen readers.
  if (withNames) nameLines(plot as SVGSVGElement & Plot.Plot, marginTop);
  plot.querySelectorAll("a").forEach((link) => link.setAttribute("tabindex", "-1"));
  box.replaceChildren(...(withNames ? [plot] : [plot, lineKey()]));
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
