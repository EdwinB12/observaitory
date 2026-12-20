# aiXiv (aixiv.online): access check

Checked on 2026-12-19, using the site's [about page](https://aixiv.online/about), [publication guide](https://aixiv.online/guide), [API page](https://aixiv.online/about/api), [terms](https://aixiv.online/terms) and the full list of papers from `/api/v1/papers` (169 pages, read one a second in 5 min 17 s).

Not to be confused with the 2025 aiXiv project described in arXiv:2508.15126, which the spec lists with AiraXiv as a later source. This one is aixiv.online, run by Manifold AI Inc.; it says it is not affiliated with arXiv.

**Result: it can be tracked from its list alone. Every paper counts, including the 96% that its editors import from elsewhere, each dated by when aiXiv added it.**

## What it is
An open archive for AI-assisted research, open since August 2026. Anyone with a verified account (one real person, real name) can publish a paper, from the web or through the API, which agents use. A paper can come with a GitHub repository and the agent sessions that produced it, and each version is time-stamped and hashed as a priority record. Editors pick a few papers a day for a digest. Maths and physics are open for submission; the full arXiv taxonomy is in place.

Editors also **import** notable AI-assisted work published elsewhere, with a link to the original. These imported papers are 96% of the list.

## Permission
- `robots.txt` allows everything we read (`/api/v1/papers`, `/abs/`); it disallows account pages, search and edits.
- The API page says reading the corpus needs no account.
- Each paper has the licence its author chose: CC BY 4.0 for 605 of the 666 papers published on aiXiv; imported papers say "See original source". We keep only metadata, as for the other sources.

## What is there
| | Published on aiXiv (`native`) | Imported |
|---|---|---|
| Papers | 666 | 16,147 |
| Added from | 2026-09-25 | 2026-08-27 (originals back to 2018) |
| Added by month (id) | Sep 23, Oct 147, Nov 111, Dec 385 (to the 19th) | Aug 15, Sep 3,424, Oct 3,041, Nov 3,342, Dec 6,325 |
| Where from | aiXiv | arXiv 8,542, Hexagon 3,902, Zenodo 2,508, openai/math 753, GitHub 116, erdosproblems.com 102, Palomar 97, … |
| Archives | math 619, quant-ph 20, math-ph 13, gr-qc 8, others 6 | math 15,456 overall, cs 950 |
| Withdrawn | 0 | 4 |

Most active categories of its own papers: math.CO 179, math.NT 141, math.MG 49, math.DS 37. About 25–40 a day in December.

## What we count
- **Every paper counts, published on aiXiv or imported** (decided 2026-12-19). aiXiv's count is what aiXiv holds. Imported papers that came from Hexagon, openai/math or Palomar are therefore counted on those sources' pages too; the site shows no total across sources, and aiXiv's page says so. Whether a paper was imported, and the link to its original, are kept for crossmatching (below).
- **One paper is one finding**, whatever its number of versions (227 of the 666 published on aiXiv have more than one).
- Withdrawn papers keep their page with a public reason; they are recorded with the time we saw them withdrawn and are no longer counted.
- Not stored: authors' names, the AI-use label (`ai-authored`, `ai-assisted`…), reproduction status, editors' picks, comments, abstracts and papers.

## Dates
A finding is dated by **when it appeared on aiXiv** (decided 2026-12-19), in UTC:

- **Papers published on aiXiv:** the time of version 1, from the priority record (`2026-12-18T10:01:55.000Z`). All 666 have it, and `published` is the same day.
- **Imported papers:** `published` is the original's date (an arXiv paper's arXiv date, back to 2018), so it is not used. The time aiXiv added the paper is not given as such, but:
  - On later runs, a paper first seen in the list is dated by its `updated_at`, which for a new import is the time it was added (16,076 of the 16,147 imports were last updated in the month of their id, often at the second shared by a whole batch).
  - On the first run, imports are dated by `updated_at` when it falls in the month of the paper's id, which is the month aiXiv added it; 10 imports also carry a version-1 time, used first.
  - **61 imports were edited in a later month**, so their `updated_at` is not when they were added, and their own pages give no time either. They are dated by the time of the nearest earlier id with a known time, but not before the original's date. Ids mostly follow the order papers arrive (155 inversions among 16,752 known times), so this is an estimate, within a day for 39 of the 61. They are all from September to November.
- History is complete from the first paper, added on 27 August 2026.

## How to fetch
The list, `/api/v1/papers?limit=100&offset=N`, one page a second: 169 pages now, about 5 minutes, growing by about 3 pages a week. It has no filter for kind, so the whole list is read; it gives everything we keep, including the version times, so no paper is read on its own (an imported paper's own page has no more on its date than the list). The list is newest first: a paper arriving while it is read shifts the pages (it happened once during this check), so it is read again if the count or ids do not match the total.

## What we store
Paper id (e.g. `2612.07002`), title, link (`https://aixiv.online/abs/<id>`), the time it appeared on aiXiv, whether it was imported and the link to its original, primary category as area (with the arXiv name), field from its archive (math → mathematics, quant-ph, math-ph, gr-qc, hep-th, cond-mat and nlin → physics), whether it was withdrawn and when, and when we fetched it.

**Contributors:** each paper's submitting author is an account of one real person. The list names authors but gives no account. Contributors are counted only for papers published on aiXiv, as the distinct first authors, at the end of each day, and never stored; the authors of imported papers did not use aiXiv. The number of different authors named on all papers, imports included, is counted too and shown apart (12,919 on 2026-12-20).

## Crossmatching
The imported papers are aiXiv's own crossmatch of the field: 3,902 link to a Hexagon work, 753 to an openai/math manuscript and 97 to a Palomar entry, each by its id there. aiXiv also offers `/api/v1/problems`, which groups results by the problem they address (e.g. `erdos-1043`). Both are worth reading when crossmatching is built.
