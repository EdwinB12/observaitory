/** The data of "Models and tools named together" (spec.md §8.4), and what its page and preview image share. */
import { forceCollide, forceLink, forceManyBody, forceSimulation, forceX, forceY } from "d3-force";
import { companyColours } from "./figures.ts";

export interface PairNode {
  name: string;
  company: string;
  kind: "model" | "tool";
  /** Contributions naming it. */
  count: number;
  /** Day of the first, UTC. */
  first: string;
  /** Its largest platforms, with their contributions naming it. */
  platforms: [string, number][];
}

export interface AiPairs {
  until: string;
  /** Contributions naming more than one model or tool, and those naming only one company's. */
  several: number;
  oneCompany: number;
  /** Most named first. */
  nodes: PairNode[];
  /** Indices into the nodes and contributions naming both, strongest first. */
  links: [number, number, number][];
}

/** The companies with a colour of their own, most named first, then "Other companies". */
export function companies(data: AiPairs, shown = 5): { names: string[]; colour: (company: string) => string } {
  const total = new Map<string, number>();
  for (const n of data.nodes) total.set(n.company, (total.get(n.company) ?? 0) + n.count);
  const names = [...total].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, shown).map(([c]) => c);
  const all = [...names, "Other companies"];
  const colours = companyColours(all);
  const of = new Map(all.map((c, k) => [c, colours[k]]));
  return { names: all, colour: (company) => of.get(company) ?? colours[colours.length - 1] };
}

export interface Placed {
  node: PairNode;
  x: number;
  y: number;
  r: number;
}

/** Circle radius: its area follows the contributions naming the model or tool. */
export function radius(count: number, largest: number, narrow: boolean): number {
  const [low, high] = narrow ? [3.5, 30] : [4, 40];
  return low + (high - low) * Math.sqrt(Math.max(0, count - 1) / Math.max(1, largest - 1));
}

/**
 * Places the models and tools of the pairs named at least `min` times in a `width` × `height` box, the same way
 * every time. Small groups apart from the main one are held near the centre, so they don't push it
 * into a corner. On a narrow screen everything is smaller and closer, and the drawing taller.
 */
export function layout(
  data: AiPairs,
  min: number,
  width: number,
  height: number,
  narrow: boolean,
): { placed: Placed[]; links: [Placed, Placed, number][] } {
  const kept = data.links.filter(([, , n]) => n >= min);
  const used = [...new Set(kept.flatMap(([a, b]) => [a, b]))].sort((a, b) => a - b);
  const largest = data.nodes[0]?.count ?? 1;
  const s = narrow ? 0.62 : 1;
  type Sim = Placed & { index?: number; vx?: number; vy?: number; i: number };
  // Start on a circle, by rank, so the layout is the same on every visit.
  const nodes: Sim[] = used.map((i, k) => {
    const angle = k * 2.39996;
    const d = 30 * Math.sqrt(k + 1);
    return { node: data.nodes[i], i, r: radius(data.nodes[i].count, largest, narrow), x: width / 2 + d * Math.cos(angle), y: height / 2 + d * Math.sin(angle) };
  });
  const at = new Map(nodes.map((n) => [n.i, n]));
  // The groups joined to each other.
  const parent = new Map(used.map((i) => [i, i]));
  const root = (i: number): number => (parent.get(i) === i ? i : root(parent.get(i)!));
  for (const [a, b] of kept) parent.set(root(a), root(b));
  const size = new Map<number, number>();
  for (const i of used) size.set(root(i), (size.get(root(i)) ?? 0) + 1);
  const main = [...size].sort((a, b) => b[1] - a[1])[0]?.[0];
  const pull = (d: Sim) => (root(d.i) === main ? 1 : narrow ? 2 : 1.3);
  const links = kept.map(([a, b, n]) => ({ source: at.get(a)!, target: at.get(b)!, n }));
  const simulation = forceSimulation(nodes)
    .force(
      "link",
      forceLink(links)
        .distance((l) => s * (70 + 120 / Math.sqrt(1 + Math.log(l.n))))
        .strength((l) => Math.min(1, 0.15 + Math.log(l.n) / 14)),
    )
    .force("charge", forceManyBody<Sim>().strength((d) => s * s * (-140 - d.r * 14)))
    .force("collide", forceCollide<Sim>((d) => d.r + 14 * s).strength(0.9))
    .force("x", forceX<Sim>(width / 2).strength((d) => pull(d) * (narrow ? 0.3 : 0.12)))
    .force("y", forceY<Sim>(height / 2).strength((d) => pull(d) * (narrow ? 0.06 : 0.16)))
    .stop();
  simulation.tick(400);
  if (nodes.length) {
    // Fit the drawing in the box, with room for the names.
    const xs = nodes.map((n) => n.x), ys = nodes.map((n) => n.y); // prettier-ignore
    const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
    const pad = 60 * (0.5 + s / 2);
    const k = Math.min((width - 2 * pad) / (x1 - x0 || 1), (height - 2 * pad) / (y1 - y0 || 1), 1.6);
    for (const n of nodes) {
      n.x = width / 2 + (n.x - (x0 + x1) / 2) * k;
      n.y = height / 2 + (n.y - (y0 + y1) / 2) * k;
    }
  }
  return { placed: nodes, links: links.map((l) => [l.source, l.target, l.n]) };
}

/** The name drawn on the figure: the details say when no version was given. */
export function shortName(name: string): string {
  return name.replace(/, version not stated$/, "");
}

/** The slider runs on a log scale, from 1 to a quarter of the strongest pair, in round steps. */
export function minimum(position: number, strongest: number): number {
  const top = Math.max(2, strongest / 4);
  const raw = Math.exp((position / 100) * Math.log(top));
  if (raw < 10) return Math.max(1, Math.round(raw));
  const magnitude = 10 ** Math.floor(Math.log10(raw));
  return [1, 1.5, 2, 2.5, 3, 4, 5, 6, 7.5, 10].reduce((best, m) =>
    Math.abs(m * magnitude - raw) < Math.abs(best * magnitude - raw) ? m : best,
  ) * magnitude;
}

/** The position that gives a minimum closest to `wanted`. */
export function position(wanted: number, strongest: number): number {
  let best = 0;
  for (let p = 0; p <= 100; p++)
    if (Math.abs(minimum(p, strongest) - wanted) < Math.abs(minimum(best, strongest) - wanted)) best = p;
  return best;
}

/** Made-up models and tools, the same on every build. */
export function examplePairs(): AiPairs {
  const nodes: PairNode[] = [
    ["Model A1", "Company A", "model", 900],
    ["Tool A", "Company A", "tool", 800],
    ["Model B1", "Company B", "model", 600],
    ["Tool B", "Company B", "tool", 500],
    ["Model A2", "Company A", "model", 300],
    ["Model C1", "Company C", "model", 250],
    ["Tool C", "Company C", "tool", 200],
    ["Model B2", "Company B", "model", 120],
  ].map(([name, company, kind, count]) => ({
    name: name as string,
    company: company as string,
    kind: kind as "model" | "tool",
    count: count as number,
    first: "2026-09-07",
    platforms: [["Platform A", Math.round((count as number) * 0.7)], ["Platform B", Math.round((count as number) * 0.3)]],
  }));
  return {
    until: "2026-12-19",
    several: 1500,
    oneCompany: 1300,
    nodes,
    links: [
      [0, 1, 700],
      [2, 3, 450],
      [5, 6, 180],
      [1, 4, 220],
      [0, 2, 90],
      [3, 7, 80],
      [1, 3, 40],
      [0, 5, 12],
    ],
  };
}
