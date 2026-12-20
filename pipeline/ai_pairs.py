"""The file of the "Models and tools named together" observation (spec.md §8.4): every AI model and
tool named,
and every pair named in the same contribution, across every source.

A pair means the two names were given together, not that one ran inside the other. Like "Which
model, over time", this adds every source together (spec.md §7.1).
"""

from collections import Counter
from collections.abc import Iterable, Mapping
from datetime import date
from itertools import combinations
from typing import Any

from pipeline import ai_models
from pipeline.build import _published
from pipeline.config import Source
from pipeline.records import Record

PLATFORMS = 4  # largest sources shown for each model or tool


def files(
    sources: Mapping[str, Source],
    records: Iterable[Record],
    end: date,
    catalogue: ai_models.Catalogue,
) -> dict[str, Any]:
    """`pairs.json`, for the active records up to `end`."""
    count: Counter[str] = Counter()
    pairs: Counter[tuple[str, str]] = Counter()
    by_source: dict[str, Counter[str]] = {}
    first: dict[str, date] = {}
    names: dict[str, ai_models.Name] = {}
    several = one_company = 0
    for record in records:
        if record.status != "active" or _published(record) > end:
            continue
        found = ai_models.classify(catalogue, record.ai_models or [])
        # A company's name alone ("OpenAI") names no model or tool.
        named = {n.name: n for n in found.names if n.generic != "company"}
        if not named:
            continue
        day = _published(record)
        for name, n in named.items():
            names[name] = n
            count[name] += 1
            by_source.setdefault(name, Counter())[record.source] += 1
            first[name] = min(first.get(name, day), day)
        if len(named) > 1:
            several += 1
            one_company += len({n.company for n in named.values()}) == 1
            pairs.update(combinations(sorted(named), 2))
    order = sorted(count, key=lambda n: (-count[n], n))
    index = {name: i for i, name in enumerate(order)}

    def platforms(name: str) -> list[list[Any]]:
        ranked = sorted(by_source[name].items(), key=lambda i: (-i[1], i[0]))[:PLATFORMS]
        return [[sources[k].name if k in sources else k, c] for k, c in ranked]

    return {
        "pairs.json": {
            "until": end.isoformat(),
            "several": several,
            "oneCompany": one_company,
            "nodes": [
                {
                    "name": name,
                    "company": names[name].company,
                    "kind": names[name].kind,
                    "count": count[name],
                    "first": first[name].isoformat(),
                    "platforms": platforms(name),
                }
                for name in order
            ],
            # Indices into the nodes, the more named first; strongest pairs first.
            "links": sorted(
                ([*sorted((index[a], index[b])), c] for (a, b), c in pairs.items()),
                key=lambda link: (-link[2], link[0], link[1]),
            ),
        }
    }
