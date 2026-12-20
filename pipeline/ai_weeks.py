"""The file of the "Which model, over time" observation (spec.md §8.4): by week, the AI models
named, by company and by model.

Every name counts the same, whatever its source: this is the one place where sources are added
together (spec.md §7.1). What the lines shown leave out is counted too, so that a week's shares
always add up to 100%.
"""

from collections import Counter
from collections.abc import Iterable, Mapping
from datetime import date, timedelta
from typing import Any

from pipeline import ai_models
from pipeline.build import _published
from pipeline.config import Source
from pipeline.records import Record

MIN = 20  # contributions naming a model, for a week's share
COMPANIES = 5
MODELS = 8
NO_VERSION = "Version not stated"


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
) -> dict[str, Any]:
    """`weeks.json`, for the active records up to `end`."""
    # By source and week: contributions, those naming a model, names by company and by model.
    counts: dict[str, dict[date, list[Any]]] = {}
    for record in records:
        if record.status != "active" or _published(record) > end:
            continue
        found = ai_models.classify(catalogue, record.ai_models or [])
        named = {n.name: n for n in found.names if n.kind == "model"}.values()
        week = counts.setdefault(record.source, {}).setdefault(
            _monday(_published(record)), [0, 0, Counter(), Counter()]
        )
        week[0] += 1
        if named:
            week[1] += 1
            week[2].update(n.company for n in named)
            week[3].update(NO_VERSION if _vague(n) else n.name for n in named)
    keys = [k for k in sources if any(w[1] for w in counts.get(k, {}).values())]
    every: dict[date, list[Any]] = {}
    for key in keys:
        for week, values in counts[key].items():
            into = every.setdefault(week, [0, 0, Counter(), Counter()])
            for j, value in enumerate(values):
                into[j] += value
    enough = [w for w, values in every.items() if values[1] >= MIN]
    if not enough:
        return {"weeks.json": {"until": end.isoformat(), "weeks": [], "sources": []}}

    def ranked(index: int, limit: int) -> list[str]:
        """The most named."""
        names = sum((values[index] for values in every.values()), Counter())
        names.pop(NO_VERSION, None)
        return [name for name, _ in sorted(names.items(), key=lambda i: (-i[1], i[0]))][:limit]

    companies = ranked(2, COMPANIES)
    models = ranked(3, MODELS)
    company_of = {n.name: n.company for n in catalogue.names}
    weeks = []
    week = min(enough)
    while week <= _monday(end):
        weeks.append(week)
        week += timedelta(days=7)

    def row(values: list[Any] | None) -> list[Any]:
        total, named, by_company, by_model = values or [0, 0, Counter(), Counter()]
        shown = [by_company[c] for c in companies]
        shown_models = [by_model[m] for m in [*models, NO_VERSION]]
        return [
            total,
            named,
            [*shown, by_company.total() - sum(shown)],
            [*shown_models, by_model.total() - sum(shown_models)],
        ]

    return {
        "weeks.json": {
            "until": end.isoformat(),
            "min": MIN,
            "weeks": [w.isoformat() for w in weeks],
            "sources": [{"key": k, "name": sources[k].name} for k in keys],
            "companies": [*companies, "Other companies"],
            "models": [
                *([m, company_of.get(m, "")] for m in models),
                [NO_VERSION, ""],
                ["Other models", ""],
            ],
            "perSource": {key: [row(counts[key].get(w)) for w in weeks] for key in keys},
            "all": [row(every.get(w)) for w in weeks],
        }
    }
