/**
 * Search over the split index written by `pipeline/search.py` (spec.md §9). Runs in the browser:
 * a query fetches only the files for its words, then the records it shows.
 * Words are read with the same rules as the pipeline; its stop words and letters come in meta.json.
 */

import { fold } from "./fold.ts";
import { followUpWord } from "./overview.ts";

export interface Meta {
  count: number;
  until: string;
  chunk: number;
  keyFiles: number;
  /** `steps`: its follow-ups are the steps of a proof. */
  sources: { key: string; name: string; steps?: boolean }[];
  fields: { key: string; name: string }[];
  /** arXiv areas with at least one contribution, by code (spec.md §9). */
  areas?: { key: string; name: string }[];
  namespaces: string[];
  split: Record<string, string[]>;
  stopWords: string[];
  letters: Record<string, string>;
}

interface Facets {
  source: string;
  field: string;
  kind: string;
  foldUnder: Record<string, number>;
  copyOf: Record<string, number>;
  days: [string, number][];
  /** Each version of a problem with no accepted result yet: its name and its steps. */
  steps?: [string, number[]][];
}

/**
 * Title, link, day published and, for the first posting of a work, its other postings as
 * [source, link].
 */
export type Row = [string, string, string, [number, string][]];

export interface Filters {
  source?: string;
  field?: string;
  /** An arXiv area's code, such as "math.NT". */
  area?: string;
  from?: string;
  to?: string;
}

export interface Hits {
  /** Records to list, newest first. */
  ids: number[];
  /** For a listed result: how many of its follow-ups also match. For a listed step towards a
   * version with no result: how many more steps towards it match (see `towards`). */
  folded: Map<number, number[]>;
  /** How many records match: those listed, folded and copies together. */
  matches: number;
  /** How many of them are grouped with another posting of the same work. */
  copies: number;
  /** The query was an identifier, looked up as such. */
  identifier: string | null;
}

const DIGITS = "0123456789abcdefghijklmnopqrstuvwxyz";

/** Ids from a list of gaps, as written by the pipeline. */
function undelta(deltas: number[]): number[] {
  let last = 0;
  return deltas.map((d) => (last += d));
}

function intersect(a: number[], b: number[]): number[] {
  const out: number[] = [];
  for (let i = 0, j = 0; i < a.length && j < b.length; ) {
    if (a[i] === b[j]) (out.push(a[i]), i++, j++);
    else if (a[i] < b[j]) i++;
    else j++;
  }
  return out;
}

/** FNV-1a over code points, as `key_file` in the pipeline. */
function keyFile(key: string, files: number): string {
  let value = 0x811c9dc5;
  for (const char of key) value = Math.imul(value ^ char.codePointAt(0)!, 0x01000193) >>> 0;
  return (value % files).toString(16).padStart(2, "0");
}

function fileName(prefix: string): string {
  return [...prefix].map((c) => (/^[a-z0-9]$/i.test(c) ? c : `~${c.codePointAt(0)!.toString(16)}`)).join("");
}

/** Sources whose own numbers look like arXiv ids, so they need a prefix. */
const NUMBERED = ["hex", "aixiv", "clawrxiv"];
/** Own ids that name their source, as the source writes them, and their namespace. */
const OWN_IDS: [RegExp, string][] = [
  [/^clawxiv\.\d{4}\.\d{4,5}$/, "clawxiv"],
  [/^ask-\d{4}\.\d{4,5}$/, "askully"],
  [/^palomar-\d{4}-\d{2}-\d{2}-\d+$/, "palomar"],
  [/^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/, "proofxiv"],
];

/** A file of the index could not be fetched, which is not the same as finding nothing. */
export class LoadError extends Error {}

export class SearchIndex {
  readonly meta: Meta;
  private base: string;
  private facets: Facets;
  private files = new Map<string, Promise<any>>();
  private stop: Set<string>;
  /** For a step towards a version with no result: the version's place in `facets.steps`. */
  private version = new Map<number, number>();

  private constructor(base: string, meta: Meta, facets: Facets) {
    this.base = base;
    this.meta = meta;
    this.facets = facets;
    this.stop = new Set(meta.stopWords);
    (facets.steps ?? []).forEach(([, deltas], v) => {
      for (const id of undelta(deltas)) this.version.set(id, v);
    });
  }

  /** The index, or null when it has no files (example data) or they could not be fetched. */
  static async open(base = "/data/search/"): Promise<SearchIndex | null> {
    const get = async (path: string) => {
      const response = await fetch(base + path).catch(() => null);
      return response?.ok ? response.json() : null;
    };
    const [meta, facets] = await Promise.all([get("meta.json"), get("facets.json")]);
    return meta && facets ? new SearchIndex(base, meta, facets) : null;
  }

  /** A file, fetched once. One that could not be fetched is asked for again the next time. */
  private file(path: string): Promise<any> {
    if (!this.files.has(path)) {
      const load = this.load(path);
      load.catch(() => this.files.delete(path));
      this.files.set(path, load);
    }
    return this.files.get(path)!;
  }

  private async load(path: string): Promise<any> {
    try {
      const response = await fetch(this.base + path);
      // No word, or no identifier, belongs in a file that does not exist: it finds nothing.
      if (response.status === 404 && !path.startsWith("records/")) return {};
      if (response.ok) return await response.json();
    } catch {
      // No connection, or an answer cut short.
    }
    throw new LoadError(path);
  }

  fold(text: string): string {
    return fold(text, this.meta.letters);
  }

  words(text: string): string[] {
    const found = this.fold(text).match(/[\p{L}\p{N}]+/gu) ?? [];
    return [...new Set(found.filter((w) => w.length > 1 && !this.stop.has(w)))];
  }

  /** Whether a query has only words that are never searched, such as "the" or "C++". */
  onlyIgnored(query: string): boolean {
    return query.trim() !== "" && !this.identifier(query) && this.words(query).length === 0;
  }

  /** Whether a query is a bare number, read as an arXiv id but perhaps a platform's own. */
  bareNumber(query: string): boolean {
    return /^\d{4}\.\d{4,5}(v\d+)?$/i.test(query.trim());
  }

  /** Whether a query is an id that names its source, such as "ASK-2612.00016". */
  named(query: string): boolean {
    return OWN_IDS.some(([form]) => form.test(query.trim().toLowerCase()));
  }

  /** The canonical key of a query that is an identifier (spec.md §6.1), or null. */
  identifier(query: string): string | null {
    const q = query.trim().replace(/^https?:\/\/(dx\.)?doi\.org\//i, "");
    let m: RegExpMatchArray | null;
    if ((m = q.match(/^(?:oeis[:\s]*)?a(\d{6})$/i))) return `oeis:a${m[1]}`;
    if ((m = q.match(/^erd[oő]s(?:\s*problems?)?\s*[:#]?\s*(\d+)$/i))) return `erdos:${Number(m[1])}`;
    if ((m = q.match(/^(?:doi[:\s]*)?(10\.\d{4,9}\/\S+)$/i))) return `doi:${m[1].toLowerCase()}`;
    if ((m = q.match(/^(?:arxiv[:\s]*)?(\d{4}\.\d{4,5})(?:v\d+)?$/i))) return `arxiv:${m[1]}`;
    const own = OWN_IDS.find(([form]) => form.test(q.toLowerCase()));
    if (own) return `${own[1]}:${q.toLowerCase()}`;
    if ((m = q.match(/^([a-z]+):\s*(\d{4}\.\d{4,5})(?:v\d+)?$/i)) && NUMBERED.includes(m[1].toLowerCase())) {
      return `${m[1].toLowerCase()}:${m[2]}`;
    }
    if ((m = q.match(/^([a-z]+):(\S+)$/i)) && this.meta.namespaces.includes(m[1].toLowerCase())) {
      return `${m[1].toLowerCase()}:${m[2].toLowerCase()}`;
    }
    return null;
  }

  /** Every record with a word starting with `word`. */
  private async withWord(word: string): Promise<number[]> {
    const prefix = word.slice(0, 2);
    const split = this.meta.split[prefix];
    const parts = !split
      ? [prefix]
      : word.length > 2
        ? split.includes(word[2]) ? [word.slice(0, 3)] : []
        : [prefix, ...split.map((c) => prefix + c)];
    const groups = await Promise.all(parts.map((p) => this.file(`words/${fileName(p)}.json`)));
    const ids = new Set<number>();
    for (const group of groups) {
      for (const [w, deltas] of Object.entries(group as Record<string, number[]>)) {
        if (w.startsWith(word)) for (const id of undelta(deltas)) ids.add(id);
      }
    }
    return [...ids].sort((a, b) => a - b);
  }

  /** The records an area's tile counts. */
  private async inArea(code: string): Promise<number[]> {
    const deltas = await this.file(`areas/${code.toLowerCase()}.json`);
    return Array.isArray(deltas) ? undelta(deltas) : [];
  }

  /** An area's name, or null if it has no contributions. */
  areaName(code: string): string | null {
    return this.meta.areas?.find((a) => a.key === code)?.name ?? null;
  }

  private async withKey(key: string): Promise<number[]> {
    const group = await this.file(`keys/${keyFile(key, this.meta.keyFiles)}.json`);
    return group[key] ? undelta(group[key]) : [];
  }

  /** The id range of records published from `from` to `to`, both days included. */
  private range(from?: string, to?: string): [number, number] {
    let lo = 0;
    let hi = this.meta.count;
    if (to) lo = this.facets.days.find(([day]) => day <= to)?.[1] ?? this.meta.count;
    if (from) hi = this.facets.days.find(([day]) => day < from)?.[1] ?? this.meta.count;
    return [lo, hi];
  }

  /** Source and field: checked on every posting of a work. */
  private posting(id: number, f: Filters): boolean {
    const { source, field } = this.facets;
    if (f.source && source[id] !== DIGITS[this.meta.sources.findIndex((s) => s.key === f.source)]) return false;
    if (f.field && field[id] !== DIGITS[this.meta.fields.findIndex((s) => s.key === f.field)]) return false;
    return true;
  }

  /** The records for a query and filters, newest first, with copies and follow-ups folded. */
  async search(query: string, filters: Filters = {}): Promise<Hits> {
    const identifier = this.identifier(query);
    let ids: number[] | null = null;
    if (identifier) ids = await this.withKey(identifier);
    else {
      for (const list of await Promise.all(this.words(query).map((w) => this.withWord(w)))) {
        ids = ids === null ? list : intersect(ids, list);
      }
    }
    if (filters.area) {
      const area = await this.inArea(filters.area);
      ids = ids === null ? area : intersect(ids, area);
    }
    const [lo, hi] = this.range(filters.from, filters.to);
    if (ids === null) ids = Array.from({ length: Math.max(0, hi - lo) }, (_, i) => lo + i);
    // Copies of a work are listed once, under its first posting; dates apply to that posting
    // (spec.md §9).
    const firsts = new Set<number>();
    let matches = 0;
    for (const id of ids) {
      if (!this.posting(id, filters)) continue;
      const first = this.facets.copyOf[id] ?? id;
      if (first < lo || first >= hi) continue;
      matches++;
      firsts.add(first);
    }
    // With a filter, the posting listed may not match itself, so copies are what is left over.
    const copies = matches - firsts.size;
    ids = [...firsts].sort((a, b) => a - b);
    // A follow-up whose result is also listed is counted under it.
    const listed = new Set(ids);
    const folded = new Map<number, number[]>();
    const group = (under: number, id: number) => {
      const list = folded.get(under);
      if (list) list.push(id);
      else folded.set(under, [id]);
    };
    ids = ids.filter((id) => {
      const top = this.facets.foldUnder[id];
      if (top === undefined || !listed.has(top)) return true;
      group(top, id);
      return false;
    });
    // Steps towards a version with no result fold under the newest of them that matches.
    const newest = new Map<number, number>();
    ids = ids.filter((id) => {
      const v = this.version.get(id);
      if (v === undefined) return true;
      const head = newest.get(v);
      if (head === undefined) return (newest.set(v, id), true);
      group(head, id);
      return false;
    });
    return { ids, folded, matches, copies, identifier };
  }

  /** For a step towards a version of a problem with no accepted result yet: its name. */
  towards(id: number): string | null {
    const v = this.version.get(id);
    return v === undefined ? null : this.facets.steps![v][0];
  }

  isFollowUp(id: number): boolean {
    return this.facets.kind[id] === "f";
  }

  /** "step" or "follow-up", as this record's platform has them. */
  followUpWord(id: number): string {
    return followUpWord(this.meta.sources[DIGITS.indexOf(this.facets.source[id])].steps);
  }

  sourceName(id: number): string {
    return this.meta.sources[DIGITS.indexOf(this.facets.source[id])].name;
  }

  fieldName(id: number): string {
    return this.meta.fields[DIGITS.indexOf(this.facets.field[id])].name;
  }

  /** The shown fields of some records. */
  async rows(ids: number[]): Promise<Map<number, Row>> {
    const chunks = [...new Set(ids.map((id) => Math.floor(id / this.meta.chunk)))];
    const loaded = await Promise.all(chunks.map((n) => this.file(`records/${n}.json`)));
    const rows = new Map<number, Row>();
    for (const id of ids) {
      const chunk = loaded[chunks.indexOf(Math.floor(id / this.meta.chunk))] as Row[];
      rows.set(id, chunk[id % this.meta.chunk]);
    }
    return rows;
  }
}
