/** Shape of the aggregate behind the front page, and the text derived from it. */

export type Verification = "lean_checked" | "moderated" | "unchecked";

export interface Overview {
  /** True for made-up layout data. The page labels itself when this is set. */
  example: boolean;
  snapshot: string;
  /** One entry per daily snapshot; each source's counts follow the same order. */
  dates: string[];
  sources: { name: string; field: string; cumulative: number[] }[];
  /** In date order; spec.md §5.5. */
  events: { date: string; kind: "model" | "milestone" | "tool" | "counting"; title: string; url: string }[];
  crossmatchedProblems: number;
  crossmatches: {
    key: string;
    label: string;
    field: string;
    verification: Verification;
    sources: string[];
    first: { source: string; date: string };
  }[];
}

export const VERIFICATION: Record<Verification, { label: string; color: string }> = {
  lean_checked: { label: "Lean-checked", color: "var(--teal)" },
  moderated: { label: "Moderated", color: "var(--gold)" },
  unchecked: { label: "Unchecked", color: "var(--muted)" },
};

export const formatCount = (n: number): string => n.toLocaleString("en-GB");

export const formatDate = (iso: string): string =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });

/** How much a source grew over the last `days` daily snapshots. */
export const growth = (cumulative: number[], days: number): number =>
  (cumulative.at(-1) ?? 0) - (cumulative.at(-1 - days) ?? 0);

/** The `n` sources with the most results, largest first. */
export const largestSources = (data: Overview, n: number): Overview["sources"] =>
  data.sources
    .toSorted((a, b) => (b.cumulative.at(-1) ?? 0) - (a.cumulative.at(-1) ?? 0))
    .slice(0, n);

/** "+12", "−3" or "no change" */
export const formatChange = (n: number): string =>
  n === 0 ? "no change" : `${n > 0 ? "+" : "−"}${formatCount(Math.abs(n))}`;

/** How many sources the front page shows as cells and colours in Figure 1. */
export const HIGHLIGHTED = 4;

/**
 * A colour for each highlighted source. Each source prefers a fixed colour from its
 * place in the data, so it usually keeps it when another source enters or leaves.
 */
export function highlightColors(data: Overview): Map<string, string> {
  const highlighted = new Set(largestSources(data, HIGHLIGHTED));
  const free = new Set(Array.from({ length: HIGHLIGHTED }, (_, i) => i));
  const colors = new Map<string, string>();
  data.sources.forEach((source, index) => {
    if (!highlighted.has(source)) return;
    const preferred = index % HIGHLIGHTED;
    const slot = free.has(preferred) ? preferred : Math.min(...free);
    free.delete(slot);
    colors.set(source.name, `var(--s${slot + 1})`);
  });
  return colors;
}
