/** The sitemap: every page of the site, for search engines (spec.md §12.1). */
export function sitemap(paths: string[], site: URL): string {
  const urls = paths.map((path) => `  <url><loc>${new URL(path, site).href}</loc></url>\n`);
  return `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.join("")}</urlset>\n`;
}
