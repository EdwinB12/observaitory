# observAItory

Observing AI-assisted science.

observAItory aggregates historical statistics from AI-assisted research platforms
(Hexagon, Left to Solve, Skydex, openai/math, and individual GitHub collections),
crossmatches results that refer to the same problem, and offers a search engine
over all of them. It is a static site hosted on GitHub Pages, rebuilt by GitHub Actions.

Status: early. Ten sources are tracked (see [`sources.yaml`](sources.yaml)) and fetched every day
into `data/`, starting on 19 December 2026. The site is not deployed yet.

## Development

Requires [uv](https://docs.astral.sh/uv/), which installs Python 3.12 if needed.

```bash
uv sync
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

The site requires [Node.js](https://nodejs.org/) 24 or later.

```bash
cd site
npm install
npm run dev
```

This shows the official data in `data/` (`npm run dev:example` shows made-up example data). To try fresh data on your computer,
fetch it in the main folder and start the site with `dev:local`. It goes to `local-data/`, which
git ignores.

```bash
uv run python -m pipeline.run --source skydex --local
cd site && npm run dev:local
```

## Licence

Code is under the [MIT licence](LICENSE); derived data is under [CC BY 4.0](data/LICENSE.md),
subject to each source's own terms.

See [`spec.md`](spec.md) for the product spec and [`CLAUDE.md`](CLAUDE.md) for contributor guidance.
