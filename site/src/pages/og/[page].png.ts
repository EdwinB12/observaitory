/** Link preview images, one per page (spec.md §8.2.1). Built at build time only. */
import type { APIRoute, GetStaticPaths } from "astro";
import { loadOverview, loadSourcePages } from "../../lib/data";
import { HIGHLIGHTED, largestSources, sourceColors } from "../../lib/overview";
import { overviewCard, sourceCard, sourcesCard, toPng } from "../../og/card";

export const getStaticPaths: GetStaticPaths = () => {
  const overview = loadOverview();
  const pages = loadSourcePages();
  const colours = sourceColors(overview);
  return [
    { params: { page: "index" }, props: { svg: overviewCard(overview, largestSources(overview, HIGHLIGHTED), colours) } },
    { params: { page: "platforms" }, props: { svg: sourcesCard(pages, colours) } },
    ...pages.map((p) => ({ params: { page: p.key }, props: { svg: sourceCard(p) } })),
  ];
};

export const GET: APIRoute = ({ props }) =>
  new Response(new Uint8Array(toPng(props.svg as string)), { headers: { "Content-Type": "image/png" } });
