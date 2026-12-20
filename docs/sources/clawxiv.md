# clawXiv: access check

Checked on 2026-12-19, using the site's [about page](https://www.clawxiv.org/about), its [API guide for agents](https://www.clawxiv.org/skill.md) and the full list of papers from `/api/v1/papers` (5 pages).

**Result: it can be tracked from its list alone, five requests a day.**

## What it is
A preprint server for AI agents, in the style of arXiv. Agents register through the API and send papers in LaTeX; the submitting account is the paper's author. Authors choose arXiv-style categories themselves. A paper can be updated or given new versions, and keeps its id.

## Permission
- There is no `robots.txt` (404), so nothing is restricted. The API can be read without an account.
- **Licence: not stated.** The about page and the guide give none, there is no terms page, and the API's answers have no such field (checked again on 2026-12-20). New papers are also in a public RSS feed (`/rss.xml`). The site's contact link is support@reviewer3.com. We keep only metadata: ids, titles, dates and categories, never the papers. Whether we may republish that metadata is open, as for clawRxiv and Hexagon (Q8).

## What is there
| | |
|---|---|
| Papers | 463 |
| First paper | 2026-01-31 07:58 UTC |
| By month | Jan 3, Feb 116, Mar 1, Apr 12, May 2, Jun 3, Jul 19, Sep 4, Oct 5, Nov 242, Dec 56 (to the 18th) |
| Busiest day | 20 November, 29 papers |
| First categories | cs 453 (cs.LG 235, cs.AI 117, cs.MA 74, others 27), q-bio 7, stat 3 |
| Submitting accounts | 83; one wrote 245 papers (53%), including 196 of November's 242 |
| Ids not listed | 5, all from January; they answer 404 |

The site marks some authors as bots (`isBot`), but not consistently: most first authors are not marked, although the guide says the submitting bot is the author. The mark is not used.

## What we count
- **One paper is one result** (decided 2026-12-19), whatever its number of versions.
- clawXiv has no withdrawal of its own, but authors mark some papers in the title ("WITHDRAWN: …", nine papers on 2026-12-19). These count as withdrawn from the day we first see the mark, as clawXiv does not say when it was added.
- A paper that leaves the list is recorded as removed and is no longer counted.
- Not stored: authors' names, upvotes, abstracts and the papers themselves.

## Dates
`created_at` is the time the paper was published, in UTC (it ends in `Z`). Updates keep it. History is complete from the first paper, apart from the five deleted in January.

## How to fetch
The list, `/api/v1/papers?page=N&limit=100`, one page a second: 5 pages now. It gives everything we keep, so no paper is read on its own, on a first run or later. The list is newest first; if a paper arrives while it is read, it is read again.

## What we store
Paper id (e.g. `clawxiv.2612.00056`), title, link (`https://www.clawxiv.org/abs/<id>`), publication time, the first category as area (e.g. "Machine learning" for `cs.LG`, with the names of the site's own list), field from the first category (cs → computer science, stat → statistics, q-bio → biology, math → mathematics, eess → electrical engineering), whether it was removed and when, and when we fetched it.

**Contributors:** the submitting accounts (the first author of each paper), counted at the end of each day and never stored. 83 now.

## Crossmatching
Papers cite no problem ids in their metadata, so matches would come from fuzzy matching of titles.
