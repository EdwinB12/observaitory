# whataifound: access check

Checked on 2026-12-19, using the site's registry and methodology pages and its data file, `https://whataifound.org/data/entries.json`.

**Result: it could be tracked from its data file alone, one request a day. Removed the same day (2026-12-19): it is a catalogue of notable results, many of them published papers, not a place where work is posted (spec.md §4), so it is not a source.**

## What it is
A registry of notable scientific and mathematical results that AI contributed to, across the sciences. Its editors choose each entry from what was posted elsewhere (papers, preprints, repositories, announcements) and grade it on how it was verified and how much the AI did. Corrections, independent checks and regradings are logged with each entry. Contributions come through pull requests to its GitHub repository.

## Permission
- `robots.txt` allows everything. The pages sit behind a bot checkpoint, but the data file is served openly.
- **Licence: CC BY 4.0.** We keep only what is listed under "What we store", and credit whataifound by linking to each entry.

## What is there
| | |
|---|---|
| Entries | 354 |
| Listed | from 2026-07-20 to 2026-12-10 (`added`) |
| Dates of the results themselves | from 2017 (`date`) |
| By field | mathematics 179, medicine 68, computer science 54, biology 19, physics 15, materials 5, archaeology 5, chemistry 4, astronomy 2, neuroscience 1 |
| Declared models | on every entry (`model`), 283 different texts |
| Links | GitHub 290, arXiv 176, DOI 82, Hexagon 18, openai/math 76; Palomar registrations 56 |

## What we count
- **One entry is one result** (decided 2026-12-19), dated by the day whataifound listed it (`added`), in UTC, since that is when it appeared there. The result's own date is not used.
- Corrections, checks, challenges and regradings are not counted. An entry that leaves the list is removed.
- No submitters: the editors choose the entries.
- Not stored: the grades (verification, autonomy), the people named (`humans`), the lab, claims, details, caveats, novelty checks, independent checks, discussions and the notes of revisions.

## Crossmatching
Only links to sources we track (Hexagon, openai/math, Palomar) are kept, as the same work: there, the result is itself listed. Links to arXiv and DOIs are left out, because an entry also links other people's papers about a result. Titles are written by the editors, so they are not matched with paper titles; Erdős and OEIS numbers in them still match problems.

## What we store
Entry id (e.g. `2026-07-22-dinitz-garg-goemans`), title, link (`https://whataifound.org/finding/<id>`), the day it was listed, its field (also its category), its links to tracked sources, the known names in its declared model (spec.md §7.1), whether it was removed and when, and when we fetched it.
