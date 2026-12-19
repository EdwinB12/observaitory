/**
 * Titles may hold TeX between dollar signs, e.g. "colourings of $\gcd$-$\Omega$ graphs". It is
 * rendered at build time with KaTeX, so the pages need no script; the rest is escaped as text.
 */
import katex from "katex";

const ESCAPES: Record<string, string> = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

export function escapeHtml(text: string): string {
  return text.replace(/[&<>"']/g, (c) => ESCAPES[c]);
}

/** `$…$` or `$$…$$`, not empty, with no dollar sign inside; `\$` is a plain dollar sign. */
const MATH = /(?<!\\)\$\$([^$]+?)\$\$|(?<!\\)\$([^$]+?)(?<!\\)\$/g;

/** Return a title as HTML, with its TeX rendered. TeX that KaTeX cannot read is shown as written. */
export function renderTitle(title: string): string {
  let html = "";
  let last = 0;
  for (const match of title.matchAll(MATH)) {
    const tex = match[1] ?? match[2];
    html += escapeHtml(title.slice(last, match.index).replaceAll("\\$", "$"));
    try {
      // Titles stay on one line, so display maths is set inline too.
      html += katex.renderToString(tex, { throwOnError: true, output: "htmlAndMathml" });
    } catch {
      html += escapeHtml(match[0]);
    }
    last = match.index + match[0].length;
  }
  return html + escapeHtml(title.slice(last).replaceAll("\\$", "$"));
}
