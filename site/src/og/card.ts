/**
 * Link preview images (spec.md §8.2.1): drawn as SVG, turned into 1200×630 PNG at build time.
 * Only runs at build time; nothing here reaches the browser.
 */
import { Resvg } from "@resvg/resvg-js";
import { dataKind } from "../lib/data";
import tokensCss from "../styles/tokens.css?raw";
import { formatChange, formatCount, growth, type Overview, type SourcePage } from "../lib/overview";

const W = 1200;
const H = 630;
const PAD = 64;

/** The colours come from the site's tokens, so they stay in one place. */
const tokens: Record<string, string> = (() => {
  const raw = Object.fromEntries([...tokensCss.matchAll(/--([\w-]+):\s*([^;]+);/g)].map((m) => [m[1], m[2].trim()]));
  const resolve = (value: string): string => {
    const ref = value.match(/^var\(--([\w-]+)\)$/);
    return ref ? resolve(raw[ref[1]]) : value;
  };
  return Object.fromEntries(Object.entries(raw).map(([k, v]) => [k, resolve(v)]));
})();
/** `var(--s3)` → `#d3a865` */
export const colour = (cssVar: string): string => tokens[cssVar.match(/--([\w-]+)/)?.[1] ?? ""] ?? tokens.ink;

const HEAD = "Quattrocento";
const MONO = "JetBrains Mono";
/** Relative to `site/`, where the build runs; kept in the repository so CI renders the same. */
const FONT_FILES = ["Quattrocento-Regular.ttf", "Quattrocento-Bold.ttf", "JetBrainsMono.ttf"].map((f) => `src/og/fonts/${f}`);

const escape = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

/** "18 DEC 2026" */
const shortDate = (iso: string) =>
  new Date(`${iso}T00:00:00Z`)
    .toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" })
    .toUpperCase();

const mono = (x: number, y: number, text: string, fill = tokens.muted, anchor = "start", size = 20) =>
  `<text x="${x}" y="${y}" font-family="${MONO}" font-size="${size}" letter-spacing="2" fill="${fill}" text-anchor="${anchor}">${escape(text)}</text>`;

/** Example and local data are labelled, as on the page. */
const dataLabel = () => {
  if (dataKind !== "example" && dataKind !== "local") return "";
  const text = dataKind === "example" ? "EXAMPLE DATA" : "LOCAL TEST";
  const w = text.length * 13.2 + 28;
  const x = (W - w) / 2;
  return `<rect x="${x}" y="${PAD + 12}" width="${w}" height="36" rx="4" fill="${tokens.wash}" stroke="${tokens.gold}"/>
    ${mono(W / 2, PAD + 37, text, tokens.gold, "middle", 20)}`;
};

/** The card, its wordmark, top-right note and footer; `body` fills the rest. */
function frame(topRight: string, footerLeft: string, body: string): string {
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
  <rect width="${W}" height="${H}" fill="${tokens.paper}"/>
  <rect x="24.5" y="24.5" width="${W - 49}" height="${H - 49}" rx="4" fill="${tokens.card}" stroke="${tokens.ink}" stroke-opacity="0.2"/>
  <text x="${PAD}" y="${PAD + 40}" font-family="${HEAD}" font-weight="700" font-size="38" fill="${tokens.ink}">observ<tspan fill="${tokens.gold}">AI</tspan>tory</text>
  ${mono(W - PAD, PAD + 36, topRight, tokens.muted, "end")}
  ${dataLabel()}
  ${body}
  <line x1="${PAD}" x2="${W - PAD}" y1="${H - 104.5}" y2="${H - 104.5}" stroke="${tokens.ink}" stroke-opacity="0.2"/>
  ${mono(PAD, H - 64, footerLeft)}
  ${mono(W - PAD, H - 64, "observaitory.org", tokens.ink, "end")}
</svg>`;
}

/** A polyline through `values`, scaled into the box. */
function line(values: number[], x: number, y: number, w: number, h: number, max = Math.max(...values, 1), log = false) {
  const f = (v: number) => (log ? Math.log10(1 + v) / Math.log10(1 + max) : v / max);
  const n = Math.max(values.length - 1, 1);
  return values.map((v, i) => `${(x + (i / n) * w).toFixed(1)},${(y + h - f(v) * h).toFixed(1)}`).join(" ");
}

export function sourceCard(page: SourcePage): string {
  const total = page.cumulative.at(-1) ?? 0;
  const week = growth(page.cumulative, 7);
  const body = `
  <text x="${PAD}" y="250" font-family="${HEAD}" font-size="68" letter-spacing="-2" fill="${tokens.text}">${escape(page.name)}</text>
  <text x="${PAD - 4}" y="420" font-family="${HEAD}" font-weight="700" font-size="164" letter-spacing="-6" fill="${tokens.text}">${formatCount(total)}</text>
  <text x="${PAD}" y="476" font-family="${HEAD}" font-size="34" fill="${tokens.ink}">${total === 1 ? "contribution" : "contributions"} · <tspan fill="${tokens.gold}">${escape(formatChange(week))}</tspan> in 7 days</text>
  <polyline points="${line(page.cumulative, 820, 250, 316, 210)}" fill="none" stroke="${tokens.gold}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>
  <line x1="820" x2="1136" y1="460.5" y2="460.5" stroke="${tokens.ink}" stroke-opacity="0.2"/>`;
  return frame(page.field.toUpperCase(), `DATA TO ${shortDate(page.snapshot)} · UPDATED DAILY`, body);
}

export function overviewCard(data: Overview, largest: Overview["sources"], colours: Map<string, string>): string {
  const rows = largest
    .map((s, i) => {
      const y = 330 + i * 42;
      return `<line x1="${PAD}" x2="${PAD + 28}" y1="${y - 9}" y2="${y - 9}" stroke="${colour(colours.get(s.name)!)}" stroke-width="4" stroke-linecap="round"/>
      <text x="${PAD + 44}" y="${y}" font-family="${HEAD}" font-size="28" fill="${tokens.text}">${escape(s.name)}</text>
      <text x="560" y="${y}" font-family="${MONO}" font-size="24" fill="${tokens.ink}" text-anchor="end">${formatCount(s.cumulative.at(-1) ?? 0)}</text>`;
    })
    .join("");
  const max = Math.max(...data.sources.flatMap((s) => s.cumulative), 1);
  const lines = data.sources
    .map(
      (s) =>
        `<polyline points="${line(s.cumulative, 640, 200, 496, 290, max, true)}" fill="none" stroke="${colour(colours.get(s.name)!)}" stroke-width="2.5" stroke-linejoin="round"/>`,
    )
    .join("");
  const body = `
  <text x="${PAD}" y="232" font-family="${HEAD}" font-size="54" letter-spacing="-1.5" fill="${tokens.text}">Observing <tspan fill="${tokens.gold}">AI-assisted</tspan> science</text>
  ${rows}
  ${lines}
  <line x1="640" x2="1136" y1="490.5" y2="490.5" stroke="${tokens.ink}" stroke-opacity="0.2"/>`;
  const n = data.sources.length;
  return frame(
    `${n} PLATFORM${n === 1 ? "" : "S"} TRACKED`,
    `DATA TO ${shortDate(data.dates.at(-1)!)} · COUNTS DIFFER BY PLATFORM`,
    body,
  );
}

/** Two columns of five fit the card; beyond that, the last row counts the rest. */
const SOURCES_SHOWN = 10;

export function sourcesCard(pages: SourcePage[], colours: Map<string, string>): string {
  const shown = pages.length > SOURCES_SHOWN ? pages.slice(0, SOURCES_SHOWN - 1) : pages;
  const perColumn = Math.ceil(Math.min(pages.length, SOURCES_SHOWN) / 2);
  const at = (i: number) => ({ x: i < perColumn ? PAD : 640, y: 300 + (i % perColumn) * 46 });
  const more = pages.length - shown.length;
  const rows =
    shown
      .map((p, i) => {
        const { x, y } = at(i);
        return `<line x1="${x}" x2="${x + 28}" y1="${y - 9}" y2="${y - 9}" stroke="${colour(colours.get(p.name) ?? "--ink")}" stroke-width="4" stroke-linecap="round"/>
      <text x="${x + 44}" y="${y}" font-family="${HEAD}" font-size="28" fill="${tokens.text}">${escape(p.name)}</text>
      <text x="${x + 496}" y="${y}" font-family="${MONO}" font-size="22" fill="${tokens.ink}" text-anchor="end">${formatCount(p.cumulative.at(-1) ?? 0)}</text>`;
      })
      .join("") +
    (more > 0
      ? `<text x="${at(shown.length).x + 44}" y="${at(shown.length).y}" font-family="${HEAD}" font-size="28" fill="${tokens.muted}">and ${more} more</text>`
      : "");
  const body = `
  <text x="${PAD}" y="232" font-family="${HEAD}" font-size="64" letter-spacing="-2" fill="${tokens.text}">Platforms</text>
  ${rows}`;
  const latest = pages.map((p) => p.snapshot).sort().at(-1)!;
  return frame(`${pages.length} PLATFORMS TRACKED`, `DATA TO ${shortDate(latest)} · COUNTS DIFFER BY PLATFORM`, body);
}

/** For pages without numbers. */
export function plainCard(title: string): string {
  const body = `<text x="${PAD}" y="360" font-family="${HEAD}" font-size="76" letter-spacing="-2.5" fill="${tokens.text}">${escape(title)}</text>`;
  return frame("", "OBSERVING AI-ASSISTED SCIENCE", body);
}

export function toPng(svg: string): Buffer {
  return new Resvg(svg, {
    fitTo: { mode: "width", value: W },
    font: { fontFiles: FONT_FILES, loadSystemFonts: false, defaultFontFamily: HEAD },
  })
    .render()
    .asPng();
}
