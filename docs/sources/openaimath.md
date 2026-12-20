# openai/math: access check

Checked on 2026-12-19 through the GitHub API: the repository [openai/math](https://github.com/openai/math), its README, `history.md`, `CONTENTS.md`, `overview.tex`, the README of each manuscript that is not listed, and `CONTENTS.md` at each of its releases. The numbers below are from the repository at commit `b114a05` (15 December 2026).

**Result: it can be tracked, from three files a day. It was, until 2026-12-20; then removed, as nobody outside the lab can post there (spec.md §4.2.1).** The spec's estimate (~721 manuscripts, ~373 families) was out of date.

## What it is
A collection of mathematics manuscripts written by an unreleased internal OpenAI model, which was posed about 4,000 open research problems; the outputs judged significant were kept. Every manuscript names "OpenAI" as its author. Some results have Lean formalizations (about 42% of top-line results, says the README). The repository calls the manuscripts "raw research data, rather than polished academic papers".

## Permission
- Public GitHub repository under Apache 2.0, read through the GitHub API with our token, as for Skydex.
- No people are named as authors, so there is nothing to leave out on that count.

## How it is organised
| | |
|---|---|
| Manuscripts listed in `CONTENTS.md` | 752 |
| Families | 380, numbered 001–385 (five numbers were never used in a release) |
| Subjects of families, in `overview.tex` | 17 |
| Manuscript folders in `preprints/` | 783: the 752 listed, 27 earlier versions, 3 withdrawn, 1 subsumed |

- **Manuscripts** each have a folder `preprints/<Title>-<Month>-<Day>-<Year>/` with a PDF, sources and a README. The date in the name is when it was written, not when it was published.
- **Families** group "a principal result, companion arguments, consequences, or alternative proofs". Their numbers stay, but their contents can change: family 379 was one manuscript, "VP and VNP are different", on 24 November, and seven manuscripts on "Euclidean tensor geometry" the next day.
- **Versions.** A new version is a new folder with a new date; its README has a version note linking to the previous folder, which stays. 27 manuscripts were listed in a first version on 6 October and replaced by a new one on 8 October.
- **Withdrawn** manuscripts keep their folder, with a withdrawal notice as README. Three were listed in the first release, on 6 October, and dropped from the list on 8 October.
- **Subsumed** manuscripts leave the list: "VP and VNP are different" was listed on 24 November and replaced by family 379's new manuscripts the next day.

## What we count
- **One manuscript is one result** (decided 2026-12-19), since manuscripts of one family can be different results. 752 now.
- A new version is a revision of the same manuscript and counts once, with the date of its first version.
- A manuscript that leaves the list is recorded as removed, or as withdrawn if its README gives a withdrawal notice, and is no longer counted. If its folder is deleted too, there is no README to read and it is recorded as removed (decided 2026-12-20).
- Not stored: whether a manuscript has a Lean formalization (a stage of verification), and the reasons for withdrawals.

## Dates
- The repository has 19 commits. The initial commit is the first release; each later release is one commit, merged to `main` through a pull request. A manuscript is dated by the commit that first lists it in `CONTENTS.md`. That commit is public on a branch of the repository from the start, and was merged minutes later in the releases we looked at.
- The first release is the initial commit, on 6 October 2026 at 21:58 UTC, which listed 722 manuscripts.
- Manuscripts by first release (UTC): 6 Oct 722 (3 withdrawn on 8 Oct), 26 Oct 2, 24 Nov 1 (later subsumed), 25 Nov 9, 5 Dec 6, 12 Dec 12, 15 Dec 4.
- Some manuscripts are dated in September in their folder names. The repository was created on 6 October; we found no earlier public release.
- The first run reads `CONTENTS.md` at each release once, and records the manuscripts withdrawn before it as withdrawn. After that, the history is only read when something is new or gone. A first run cannot record a manuscript that was listed and has since left without a withdrawal notice ("VP and VNP are different"), so it is not counted on the day it was listed.

## How to fetch
Each day: `CONTENTS.md` (the list), `overview.tex` (the subject of each family) and the folder list of `preprints/` (one tree request), plus the README of each new folder, to follow its version note. About four requests a day.

## What we store
For each manuscript: its first folder's name as identifier, the current title, a link to the current folder on GitHub, the date of its first release, its family number as an identifier, its family's subject as area, whether it was removed or withdrawn and when, and when we fetched it.

Areas are the 17 subjects of `overview.tex`, by family: theoretical computer science 43 families, combinatorics 37, algebraic and complex geometry 36, number theory 35, probability and statistical mechanics 29, differential geometry 29, mathematical physics 25, and ten more.

No contributors are counted: every manuscript comes from one lab.

## Crossmatching
Manuscripts rarely cite problem ids (two OEIS numbers in `CONTENTS.md`, no Erdős or arXiv ids). Matches with other sources would mostly have to come from fuzzy matching of titles, which only proposes matches.
