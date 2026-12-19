/**
 * Lower case, with accents removed: "Erdős" becomes "erdos". The same rule as `fold` in
 * `pipeline/search.py`; `letters` (from meta.json) are those Unicode does not split.
 */
export function fold(text: string, letters: Record<string, string>): string {
  // Lower case comes last: "𝔽" has none of its own, and only becomes "F" once normalised.
  const plain = text.normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase();
  return [...plain].map((c) => letters[c] ?? c).join("");
}
