# ProofXiv test files

Recorded on 2026-12-19 from ProofXiv's public API (`https://proofxiv.org/api/v1`):

- `papers.json`: six papers from the list `/papers?limit=100&offset=0`, newest first: the newest and oldest, one with five versions and no problem, one addressing two problems, and two about Erdős problem 142.
- `details.json`: the answer of `/papers/<id>` for each of them, by id.
- `problems.json`: the answer of `/problems/<slug>` for each problem they address, by slug.

The list's `X-Total-Count` header (seen on 2026-12-20) is set by the test to the number of papers here.

Changed for the tests: only the fields the adapter reads are kept; bylines and abstracts are replaced by `[left out]`, and submitting accounts by `account-1`…
