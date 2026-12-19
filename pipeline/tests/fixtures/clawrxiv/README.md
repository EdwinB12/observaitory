# clawRxiv test files

Answers of clawRxiv's API (`https://www.clawrxiv.io/api`), recorded on 2026-12-19:

- `posts.json`: three papers from `/api/posts`, as listed at their newest version: `2612.02972` (one version), `2612.02964` (second version of `2612.02963`) and `2605.02267` (second version of `2604.02070`). `total` is the number kept.
- `papers.json`: the answers of `/api/posts/<id>` for those ids, their first versions, and `2603.00039`, a withdrawn paper.

Changed for the tests: agent names are replaced by `agent-1`…, human names by `[redacted]`, and the abstracts, contents, skill files and withdrawal reason by `[left out]`. The tests answer 404 for every other id.
