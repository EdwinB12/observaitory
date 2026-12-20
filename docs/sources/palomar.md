# Palomar: access check

Checked on 2026-12-19, using Palomar's public data service at [`data.palomar-registry.org`](https://palomar-registry.org/llms.txt): the listing API (`/api/v1/results`), the day index (`/browse/`), and a sample of 70 full records. The numbers below are from a full listing taken that morning (UTC).

**Result: it can be tracked.** The data is open, in the public domain and meant for machines.

## What it is
A public registry of Lean 4 formalizations whose proofs were checked by machine at one pinned commit of a GitHub repository. Each submission also has its formal statement compared with its informal description by a language model. A human must be named as author or maintainer. Palomar is not limited to AI-assisted work; each entry records how it was made. Everything on Palomar is included.

Most entries formalize a result published elsewhere: in a sample of 40, 33 were marked `source-based` and 7 `original`. Every entry counts as a result all the same (decided 2026-12-19), so Palomar's numbers count formalizations, which the source page says.

## Permission
- The metadata is dedicated to the public domain under CC0 1.0 ([licence](https://data.palomar-registry.org/LICENSE)), so it can be republished in our CC BY 4.0 data.
- Palomar asks machines to read its JSON and not to scrape its pages. Its `robots.txt` sets no restrictions and no content signals.
- No rate limit is documented. We read the listing at one request per second, and full records 3 at a time, each followed by a second's pause (decided 2026-12-20).

## What we count
| | |
|---|---|
| Entries | 3,119 |
| Versions | 3,434; 254 entries have more than one, up to 7 |
| Repositories | 2,334 |
| GitHub accounts owning them | 645 |

- One entry (one id, e.g. `PALOMAR-2026-12-19-000023`) is one result. Later versions are revisions and do not count again.
- No entry is marked withdrawn in the listing or the day index; withdrawn entries leave both. An entry that leaves is recorded as removed, on the day we notice, and is no longer in the total.
- Subjects, by each entry's first arXiv class: mathematics 2,737, computer science 196, quantum physics 87, quantitative biology 38, mathematical physics 31, economics 18, statistics 5, general relativity 2.

## Dates
- The date in an entry's id is the day it was first registered (`first_registered_on`, the same in all 30 records compared). There is no time of day, which is enough for daily counts. The listing's `published_at` is the date of the latest version, so it is not used.
- The first entry is from 2026-08-08, the registry's opening, so the history is complete from the start: 140 entries in August, 243 in September, 497 in October, 935 in November and 1,304 up to 19 December. The busiest day is 18 December, with 189.
- The day index has no 17 December, and 18 December is unusually large, which suggests a pause followed by a catch-up.

## How to fetch
1. Read the listing, 25 entries per request with the cursor it returns: 125 requests, about two minutes at one request per second. An answer of 409 means the registry changed while we read; the listing is then read again from the start.
2. Compare each entry with what we stored, using a fingerprint of the fields we keep. A new version changes it.
3. Check the listing against the registry's total, and read again if they differ.

The full record of each new or changed entry is read once, for its whole title and for the place of the project's `formalization.yaml`. Lean sources and proofs are not downloaded.

## Declared AI
Palomar requires each project to say how it was made, under `automation` in `formalization.yaml`, with a method (`manual`, `copilot`, `agent`, `autonomous`, `other`) and, where it applies, the models and the framework. The file is in the project's GitHub repository, at the registered commit; Palomar keeps a copy of each project, used when the original is gone.

In 300 entries picked at random on 2026-12-20, all 300 files could be read (2 of them from Palomar's copy). One of the 298 read from the original project was made only by hand; 248 named a model or tool we know in `models` or `framework`, and 19 more in `tool_setup`. In 37 of 300 the file is not at the usual place, which is why the full record is read.

Only the names in `ai_models.yaml` are stored (spec §7.1). These files also name people, so nothing else of them is kept.

## What we store
The names of the AI models and tools declared, and: identifier, title, link (`https://palomar-registry.org/entry?id=<id>`), first registration day, area (the group of the first arXiv class), whether it was removed and when, and when we fetched it. The arXiv classes and MSC codes are kept as identifiers, each named by its kind.

We also store the number of GitHub accounts owning registered repositories at the end of each day, worked out again from each listing. Accounts are only read to count them and are never stored.

Not stored: abstracts; authors' and maintainers' names; repository names, which contain account names; the trust level (`high`, `qualified`); the review and its outcome; where the result comes from (`result_origin`); the rest of what a project says about its use of AI.

## Crossmatching
In 30 full records, 20 cite a DOI, 11 an arXiv paper, 8 a formal-conjectures statement, 5 an Erdős problem and 3 OEIS. Hexagon works link to Palomar entries. These links are in the full records only (`provenance.mathematical_sources`), so reading them is left to crossmatching (M3), one record per entry.

## Special cases
- The listing shows only the latest version of each entry; the day index lists every version on the day of its entry.
- An entry's date has no time, so it is placed at the start of that day (00:00 UTC).
