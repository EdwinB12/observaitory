import type { APIRoute } from "astro";
import { loadSourcePages } from "../lib/data";
import { LAUNCHED } from "../lib/launch";
import { OBSERVATIONS } from "../lib/observations";
import { sitemap } from "../lib/sitemap";

export const GET: APIRoute = ({ site }) => {
  const paths = [
    "/",
    "/search/",
    "/platforms/",
    ...loadSourcePages().map(({ key }) => `/platforms/${key}/`),
    ...OBSERVATIONS.map(({ href }) => href),
    "/method/",
  ];
  return new Response(sitemap(LAUNCHED ? paths : [], site!), { headers: { "Content-Type": "application/xml" } });
};
