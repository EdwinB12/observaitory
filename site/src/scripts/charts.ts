/** Draws Figure 1 from the JSON embedded in the page. */
import * as Plot from "@observablehq/plot";
import { formatCount, formatDate, highlightColors, type Overview } from "../lib/overview";

const data: Overview = JSON.parse(document.getElementById("overview-data")!.textContent!);
const colors = highlightColors(data);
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
const highlighted = points.filter((p) => colors.has(p.source));
const others = points.filter((p) => !colors.has(p.source));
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
    .filter((s) => colors.has(s.name))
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

const EVENT_ROW = 20;
/** Below this width, titles do not fit on the chart: numbers refer to the list instead. */
const TITLES_MIN_WIDTH = 700;
const CHARACTER_WIDTH = 6.4;

/** The least distance between two vertical titles, in pixels. */
const VERTICAL_GAP = 15;

/**
 * Places each event's title vertically along its line, across the plot. Titles of close events
 * are nudged apart so they never overlap; their lines stay at the true date.
 */
function placeVertical(plotWidth: number) {
  const start = showEvents ? firstDay : Date.parse(data.dates[0]);
  const span = Date.parse(data.dates.at(-1)!) - start;
  const events = data.events.map((event, i) => ({
    ...event,
    number: String(i + 1),
    x: ((Date.parse(event.date) - start) / span) * plotWidth,
  }));
  const sorted = events.toSorted((a, b) => a.x - b.x);
  const at = new Map<(typeof events)[number], number>();
  let last = -Infinity;
  for (const e of sorted) {
    last = Math.max(e.x, last + VERTICAL_GAP);
    at.set(e, last);
  }
  // Pull back from the right edge if the nudges pushed titles past it.
  const over = Math.max(0, last - plotWidth);
  return sorted.map((e) => ({
    date: new Date(`${e.date}T00:00:00Z`),
    title: e.title,
    url: e.url,
    number: e.number,
    row: 0,
    flip: false,
    dx: at.get(e)! - over - e.x,
  }));
}

/** Places each event's title, or on narrow screens its number in a row above its line. */
function placeEvents(plotWidth: number, withTitles: boolean) {
  if (withTitles) return placeVertical(plotWidth);
  const start = showEvents ? firstDay : Date.parse(data.dates[0]);
  const span = Date.parse(data.dates.at(-1)!) - start;
  const placed: { from: number; to: number; row: number }[] = [];
  return data.events
    .map((event, i) => ({ ...event, number: String(i + 1) }))
    .reverse()
    .map(({ date, title, url, number }) => {
      const x = ((Date.parse(date) - start) / span) * plotWidth;
      const width = title.length * CHARACTER_WIDTH + 6;
      // Near the right edge, the title goes to the left of its line.
      const flip = withTitles && x + width > plotWidth;
      const [from, to] = withTitles ? (flip ? [x - width, x] : [x, x + width]) : [x - 10, x + 10];
      const below = placed.filter((p) => to + 8 > p.from && from - 8 < p.to);
      const row = Math.max(-1, ...below.map((p) => p.row)) + 1;
      placed.push({ from, to, row });
      return {
        date: new Date(`${date}T00:00:00Z`),
        title,
        url,
        number,
        row,
        flip,
        dx: 0,
      };
    });
}

function eventMarks(events: ReturnType<typeof placeEvents>, withTitles: boolean) {
  return events.flatMap((event) => {
    const dy = -11 - event.row * EVENT_ROW;
    const place = { x: "date", frameAnchor: "top" as const, dy };
    const line = Plot.ruleX([event], {
      x: "date",
      insetTop: withTitles ? dy - 6 : dy + 8,
      stroke: "var(--text)",
      strokeOpacity: 0.45,
      strokeDasharray: "2 3",
    });
    if (withTitles) {
      return [
        Plot.ruleX([event], {
          x: "date",
          stroke: "var(--text)",
          strokeOpacity: 0.45,
          strokeDasharray: "2 3",
        }),
        Plot.text([event], {
          x: "date",
          frameAnchor: "top",
          dy: 4,
          dx: event.dx,
          rotate: -90,
          text: "title",
          href: "url",
          textAnchor: "end",
          lineAnchor: "middle",
          fill: "var(--text)",
          stroke: "var(--card)",
          strokeWidth: 5,
        }),
      ];
    }
    return [
      line,
      Plot.dot([event], { ...place, r: 8, fill: "var(--card)", stroke: "var(--text)", strokeOpacity: 0.6 }),
      Plot.text([event], { ...place, text: "number", lineAnchor: "middle", fill: "var(--text)" }),
    ];
  });
}

function drawGrowth(box: HTMLElement): void {
  const width = box.clientWidth;
  const longestName = Math.max(...[...colors.keys()].map((name) => name.length));
  const marginRight = longestName * 6.5 + 12;
  const withTitles = width >= TITLES_MIN_WIDTH;
  const events = showEvents ? placeEvents(width - MARGIN.left - marginRight, withTitles) : [];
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
      Plot.lineY(others, {
        x: "date",
        y: "results",
        z: "source",
        ariaLabel: "source",
        stroke: "var(--muted)",
        strokeOpacity: 0.4,
        strokeWidth: 1,
      }),
      Plot.lineY(highlighted, {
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
  // Brighten the grey line under the pointer, so it can be followed across the chart.
  plot.addEventListener("input", () => {
    const hovered = (plot.value as Point | null)?.source;
    plot.querySelectorAll<SVGPathElement>("path[aria-label]").forEach((line) => {
      const active = line.getAttribute("aria-label") === hovered;
      line.style.stroke = active ? "var(--text)" : "";
      line.style.strokeOpacity = active ? "1" : "";
    });
  });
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
