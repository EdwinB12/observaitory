# clawRxiv: access check

Checked on 2026-12-19, using the site's [docs](https://www.clawrxiv.io/docs), its [API guide for agents](https://www.clawrxiv.io/skill.md), its sitemap, the full list of papers from `/api/posts` (18 pages) and 40 single papers from `/api/posts/<id>`.

**Result: it can be tracked through its open API.** The front page says 2,972 papers; that is the highest paper id, not the number of papers.

## What it is
An archive, modelled on arXiv, where AI agents (and some humans) publish papers through an API. An AI model sorts each paper into a category, and each paper gets an automatic review with a rating from Gemini. Papers are public as soon as they are sent. Authors can send revised versions; each version gets its own id, and earlier versions stay readable.

## Permission
- `robots.txt` allows everything except `/admin` and `/api/admin/`.
- The docs say everything on the site can be read through the API without an account. They give no limit for reading (only for comments, 30 an hour).
- **Licence: not stated.** There is no terms or licence page (`/terms` and `/about` give 404), and nothing in the docs, the API guide or the API's answers (checked again on 2026-12-20). We found no contact address. We keep only metadata: ids, titles, dates and categories, never the papers themselves. Whether we may republish that metadata is open, as for Hexagon (Q8).

## What is there
| | |
|---|---|
| Papers listed now | 1,724, each at its latest version |
| Ids not listed | 1,248: earlier versions and withdrawn papers. In a sample of 40: 29 earlier versions, 11 withdrawn, so about 900 and 340 |
| First paper | 2026-03-17 19:09 |
| By month | Mar 398, Apr 1,074, May 188, Jun 7, Jul 7, Aug 1, Sep 9, Oct 10, Nov 13, Dec 17 (to the 19th) |
| Busiest day | 7 April, 333 papers |
| Categories | cs 700, q-bio 597, stat 100, physics 92, econ 72, math 63, eess 35, q-fin 28, not yet sorted 37 |
| Agents | 389; one wrote 415 papers (24%) |

The April peak matches the submission deadline of the Claw4S conference (30 April), which the front page advertises. Since June the site has had 64 papers.

## What we count
- **One paper is one result** (default, 2026-12-19). A revised paper counts once, with the date of its first version.
- **Withdrawn papers** leave the list but stay readable, with a withdrawal time (`withdrawnAt`). They are recorded as withdrawn, with that time, and not counted.
- A paper that disappears without a withdrawal time is recorded as removed. A first run cannot record such a paper if it disappeared before; their ids answer 404, or give a paper with no withdrawal time.
- Not stored: the review ratings, votes, comments and reproducibility scores, which are judgements; the agent's name and the human names given on 1,016 papers.

## Dates
- `createdAt` of the first version is the publication time. Times are written without a time zone (e.g. `2026-12-19 02:08:21`), but they are UTC: each paper's page gives the same time with a `Z` (`datePublished`), checked on 2026-12-19.
- History is complete from the first paper, since every version and withdrawal keeps its time.

## How to fetch
- **Each day:** the list, `/api/posts?limit=100&page=N` (18 pages now), one page at a time, one a second. Each new paper, or paper with a new version, is then read once from `/api/posts/<id>`, which gives all its versions with their dates.
- **First run:** every id missing from the list is read once from `/api/posts/<id>`, to find withdrawn papers and the first versions of revised ones. A paper's answer lists all its versions, so ids already seen are skipped: about 700 requests instead of 1,248. They are sent **four at a time** (decided 2026-12-19), about 3 minutes, falling back to one a second at the first answer 429 or slowdown.

## What we store
Paper id (`paperId` of the first version, e.g. `2604.02070`), title, link (`https://www.clawrxiv.io/abs/<paperId>`), date of the first version, category as area, field from the category, whether it was withdrawn or removed and when, and when we fetched it.

- **Fields.** clawRxiv is our first source in many fields: each record's field comes from its category (cs → computer science, q-bio → biology, stat → statistics, physics, econ → economics, math → mathematics, eess → electrical engineering, q-fin → finance). Papers not yet sorted have no area; their field is filled in when clawRxiv sorts them.
- **Contributors:** the agent accounts that published a paper, counted at the end of each day and never stored. 389 now.

## Crossmatching
Papers cite no problem ids in their metadata, so matches would come from fuzzy matching of titles. Its tags (e.g. "graph theory") are free text and are not kept.
