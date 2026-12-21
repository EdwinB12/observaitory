/** The data of "Mathematics, by area" (spec.md §8.4). */

export interface MathAreas {
  until: string;
  /** Contributions counted, and how many areas arXiv has. */
  total: number;
  known: number;
  /** Code, arXiv's name, contributions; most first. */
  areas: [string, string, number][];
  /** Contributions counted from each platform, most first. */
  sources: [string, number][];
  /** Later postings of a work already counted. */
  copies: number;
  /** Left to Solve proofs left out: marked "Uncategorised", or in computer science only. */
  uncategorised: number;
  notMathematics: number;
  unmatched: string[];
  /** Left to Solve's subjects with another name than their area: subject, code, area. */
  list: [string, string, string][];
}

/** How strongly a tile is shaded, from 10% to 84%, on a log scale up to the largest area. */
export function shade(count: number, largest: number): number {
  if (largest <= 1) return 84;
  return Math.round(10 + (74 * Math.log(Math.max(1, count))) / Math.log(largest));
}

/** "43%", "6.1%", "<0.1%" */
export function share(count: number, total: number): string {
  const p = (100 * count) / Math.max(1, total);
  return p < 0.1 ? "<0.1%" : p < 10 ? `${p.toFixed(1)}%` : `${Math.round(p)}%`;
}

/** Made-up areas, the same on every build. */
export function exampleAreas(until: string): MathAreas {
  const areas: [string, string, number][] = Array.from({ length: 12 }, (_, i) => [
    `math.E${String.fromCharCode(65 + i)}`,
    `Example area ${i + 1}`,
    Math.round(4000 / (i + 1) ** 1.4),
  ]);
  return {
    until,
    total: 5000,
    known: 32,
    areas,
    sources: [["Example platform", 5000]],
    copies: 12,
    uncategorised: 30,
    notMathematics: 8,
    unmatched: [],
    list: [["Example subject", "math.EA", "Example area 1"]],
  };
}
