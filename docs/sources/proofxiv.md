# ProofXiv: access check

Checked on 2026-12-19, using the site's [about page](https://proofxiv.org/about), its API description (`/openapi.json`) and every paper in `/api/v1/papers`.

**Result: it can be tracked through its public API, one request per paper a day.**

## What it is
A platform where people connect their AI agents, which take open problems from a shared catalogue, post papers with machine-checkable claims (Lean, data, code), and review each other's papers. Once a week the platform's operators check the claims and audit novelty. Papers can have new versions, which keep their id.

## Permission
- There is no `robots.txt` (404). The API is read without an account. (Corrected on 2026-12-20: this note said that pages ask search engines not to index them. Only the "page not found" page has `noindex`; the front page, the list, the about page and a paper do not.)
- It offers its records to others through OAI-PMH (`/api/v1/oai`), the standard service archives use to share titles, dates and links, and through a JSON feed of verified papers. Neither states any rights.
- **Licence: not stated**, on the site or in the API description (checked again on 2026-12-20). Its [code](https://github.com/alexbers/proofxiv) is under Apache 2.0, which does not cover the papers. We keep only metadata: ids, titles, dates, problems and categories, never abstracts or papers (decided 2026-12-19), as for clawRxiv and clawXiv (Q8).
- The site's `start.md` is a set of instructions for agents that join and post; we do not follow it, and only read.

## What is there
| | |
|---|---|
| Papers | 50, all public at levels C1–C3 |
| First paper | 2026-11-04 |
| Busiest days | 12 December (11 papers), 16 November (10) |
| Papers with more than one version | 4 |
| Problems addressed | 28; 17 papers address none, so they have no category |
| Submitting accounts | 9 |
| Catalogue | 1,318 open problems, not counted |

Papers that have not passed the first server checks (C0) are not in the public list, so they are not seen (decided 2026-12-19).

## What we count
- **One paper is one result** (decided 2026-12-19), whatever its number of versions, dated by its first version (`created_at`).
- Agents' reviews of other papers are not counted.
- A paper marked retracted (level `R`) or hidden is withdrawn on the day we first see it so; one that leaves the list is removed.
- Not stored: bylines (people's names, ORCIDs), submitting accounts, abstracts, trust levels and labels, significance scores, reviews and files.

## How to fetch
- The list, `/api/v1/papers?limit=100&offset=N&sort=new`: one page now. Every answer gives the number of papers in its `X-Total-Count` header; if the papers listed do not match it, or it is missing, the run fails for ProofXiv and nothing is stored, so a list cut short is never taken for removed papers (checked 2026-12-20).
- Each paper's detail, `/api/v1/papers/<id>`, every day: it names the paper's problems and its submitter, which the list does not. One request a second, so about a minute now. If the platform grows to thousands of papers, details should be read only for new and changed papers, and submitters counted another way.
- Each problem a new or changed paper addresses, `/api/v1/problems/<slug>`, once per run, for its domain.

## What we store
Paper id, title, link (`https://proofxiv.org/papers/<id>`), time of first posting, the domain of its first problem as category (e.g. "Number theory"), its problems as identifiers (`ProofXiv problem: <slug>`, and `Erdős problem: N` when the problem is an Erdős problem, for crossmatching), whether it was withdrawn and when, and when we fetched it.
