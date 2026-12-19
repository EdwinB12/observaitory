# aiXiv test files

`papers.json`: nine papers from aiXiv's list (`https://aixiv.online/api/v1/papers`), recorded on 2026-12-19, newest first:

- two published on aiXiv: `2612.07093` (quant-ph) and `2612.07002` (revised twice);
- seven imported: from Hexagon (`2612.07091`) and arXiv (`2612.07082`); one withdrawn (`2611.02782`); one edited in a later month, so its date is estimated (`2609.01826`), with the paper just before it (`2609.01825`); and the first two imports, which carry a version-1 time (`2608.00001`, `2608.00010`).

`total` is the number kept. Changed for the tests: authors are replaced by `author-N` (papers published on aiXiv) or `[redacted]` (imports), abstracts by `[left out]`, the AI-use statements by `[left out]` (their declared models by two values seen on aiXiv, then none), and comments and editorial summaries are removed.
