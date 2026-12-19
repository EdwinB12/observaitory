"""The file of the "Which AI, over time" observation (spec.md §8.4): by week, the share of
contributions naming a model that name each company's models, or each model.

Sources are never summed (spec.md §7.1): the view across sources averages each source's own
shares, so that each source counts once.
"""

from collections import Counter
from collections.abc import Iterable, Mapping
from datetime import date, timedelta
from typing import Any

from pipeline import ai_models
from pipeline.build import _published, load_events
from pipeline.config import Source
from pipeline.records import Record

MIN = 20  # contributions naming a model, for a week's share
COMPANIES = 5
MODELS = 8


def _monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


def _vague(name: ai_models.Name) -> bool:
    """A name with no version, such as "Claude, version not stated"."""
    return name.generic is not None or "not stated" in name.name


def files(
    sources: Mapping[str, Source],
    records: Iterable[Record],
    end: date,
    catalogue: ai_models.Catalogue,
    events: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """`weeks.json`, for the active records up to `end`."""
    # By source and week: contributions, those naming a model, and by company and by model.
    counts: dict[str, dict[date, list[Any]]] = {}
    for record in records:
        if record.status != "active" or _published(record) > end:
            continue
        found = ai_models.classify(catalogue, record.ai_models or [])
        named = [n for n in found.names if n.kind == "model"]
        week = counts.setdefault(record.source, {}).setdefault(
            _monday(_published(record)), [0, 0, Counter(), Counter()]
        )
        week[0] += 1
        if named:
            week[1] += 1
            week[2].update({n.company for n in named})
            week[3].update({n.name for n in named if not _vague(n)})
    keys = [k for k in sources if any(w[1] for w in counts.get(k, {}).values())]
    full = [k for k in keys if any(w[1] >= MIN for w in counts[k].values())]
    if not full:
        return {"weeks.json": {"until": end.isoformat(), "weeks": [], "sources": []}}

    def ranked(index: int, limit: int) -> list[str]:
        """The most named, by their share in each source, averaged over the sources."""
        share: Counter[str] = Counter()
        for key in full:
            named = sum(w[1] for w in counts[key].values())
            for week in counts[key].values():
                for name, n in week[index].items():
                    share[name] += n / named / len(full)
        return [name for name, _ in sorted(share.items(), key=lambda i: (-i[1], i[0]))][:limit]

    companies = ranked(2, COMPANIES)
    models = ranked(3, MODELS)
    company_of = {n.name: n.company for n in catalogue.names}
    first = min(w for k in full for w, c in counts[k].items() if c[1] >= MIN)
    weeks = []
    week = first
    while week <= _monday(end):
        weeks.append(week)
        week += timedelta(days=7)

    def row(key: str, week: date) -> list[Any]:
        total, named, by_company, by_model = counts[key].get(week, [0, 0, Counter(), Counter()])
        return [total, named, [by_company[c] for c in companies], [by_model[m] for m in models]]

    per_source = {key: [row(key, w) for w in weeks] for key in keys}

    def average(i: int) -> list[Any]:
        """The shares averaged over the sources with enough that week, each counting once."""
        rows = [per_source[k][i] for k in keys if per_source[k][i][1] >= MIN]
        if not rows:
            return [0, 0, None, None]
        mean = lambda j, n: [  # noqa: E731
            round(sum(r[j][x] / r[1] for r in rows) / len(rows), 4) for x in range(n)
        ]
        return [len(rows), sum(r[1] for r in rows), mean(2, len(companies)), mean(3, len(models))]

    since = weeks[0].isoformat()
    return {
        "weeks.json": {
            "until": end.isoformat(),
            "min": MIN,
            "weeks": [w.isoformat() for w in weeks],
            "sources": [{"key": k, "name": sources[k].name} for k in keys],
            "companies": companies,
            "models": [[m, company_of.get(m, "")] for m in models],
            "perSource": per_source,
            "all": [average(i) for i in range(len(weeks))],
            "events": [
                e
                for e in (load_events() if events is None else events)
                if since <= e["date"] <= end.isoformat()
            ],
        }
    }
