"""The file of the "Mathematics, by area" observation (spec.md §8.4): contributions in mathematics
in each of arXiv's areas, every source added together.

Only sources that sort their mathematics by subject are read. Left to Solve's subjects are sorted
into arXiv's areas through `math_areas.yaml`, kept by hand.
"""

import re
from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from functools import cache
from pathlib import Path
from typing import Any

import yaml

from pipeline import crossmatch
from pipeline.build import _published
from pipeline.config import Source
from pipeline.records import Record

LIST_FILE = Path(__file__).resolve().parent.parent / "math_areas.yaml"
# Hexagon's name for arXiv's math.MP.
ALIASES = {"math-ph": "math.MP"}


@dataclass(frozen=True)
class Areas:
    """arXiv's areas by code, and Left to Solve's subjects sorted into them."""

    names: dict[str, str]
    lefttosolve: dict[str, str]
    not_mathematics: frozenset[str]

    def subject(self, name: str) -> str | None:
        """The area of a Left to Solve subject: the one with its name, else the listed one."""
        by_name = {v.lower(): k for k, v in self.names.items()}
        return by_name.get(name.lower()) or self.lefttosolve.get(name)

    def area(self, code: str) -> str | None:
        """An arXiv code as one of the areas, or None outside mathematics."""
        code = ALIASES.get(code, code)
        return code if code in self.names else None


def load(path: Path) -> Areas:
    data = yaml.safe_load(path.read_text())
    names = {str(k): str(v) for k, v in data["areas"].items()}
    listed = {str(k): str(v) for k, v in data["lefttosolve"].items()}
    if unknown := sorted(set(listed.values()) - set(names)):
        raise ValueError(f"{path.name}: Left to Solve subjects sent to unknown areas {unknown}")
    return Areas(names, listed, frozenset(data.get("not_mathematics") or []))


@cache
def default() -> Areas:
    """The list in `math_areas.yaml`, read once."""
    return load(LIST_FILE)


def _first(record: Record, prefix: str) -> str | None:
    found = [i[len(prefix) :] for i in record.identifiers if i.startswith(prefix)]
    return found[0] if found else None


def _hexagon(record: Record, areas: Areas) -> set[str]:
    code = _first(record, "subject: ")
    return {a} if code and (a := areas.area(code)) else set()


def _palomar(record: Record, areas: Areas) -> set[str]:
    code = _first(record, "arXiv class: ")
    return {a} if code and (a := areas.area(code)) else set()


def _aixiv(record: Record, areas: Areas) -> set[str]:
    if record.field != "mathematics" or not record.subfield:
        return set()
    by_name = {v.lower(): k for k, v in areas.names.items()}
    return {by_name[record.subfield.lower()]} if record.subfield.lower() in by_name else set()


def _askully(record: Record, areas: Areas) -> set[str]:
    found = re.search(r"\((math\.[A-Z]{2})\)", record.subfield or "")
    return {a} if found and (a := areas.area(found.group(1))) else set()


READERS: dict[str, Callable[[Record, Areas], set[str]]] = {
    "hexagon": _hexagon,
    "palomar": _palomar,
    "aixiv": _aixiv,
    "askully": _askully,
}


def files(
    sources: Mapping[str, Source],
    records: Iterable[Record],
    entities: Iterable[crossmatch.Entity],
    end: date,
    areas: Areas,
) -> dict[str, Any]:
    """`areas.json`, for the active records up to `end`."""
    docs = [
        r
        for r in records
        if r.status == "active"
        and _published(r) <= end
        and (r.source in READERS or r.source == "lefttosolve")
    ]
    by_id = {r.record_id: r for r in docs}
    uncategorised = not_mathematics = 0
    unmatched: Counter[str] = Counter()
    found: dict[str, set[str]] = {}
    for record in docs:
        if record.source != "lefttosolve":
            found[record.record_id] = READERS[record.source](record, areas)
            continue
        if record.subjects is None:  # stored before subjects were read
            continue
        if not record.subjects:
            uncategorised += 1
            continue
        mine = set()
        for subject in record.subjects:
            if subject in areas.not_mathematics:
                continue
            if area := areas.subject(subject):
                mine.add(area)
            else:
                unmatched[subject] += 1
        if not mine and all(s in areas.not_mathematics for s in record.subjects):
            not_mathematics += 1
        found[record.record_id] = mine

    # A work posted on several sources counts once, under its first posting with an area.
    skip: set[str] = set()
    copies = 0
    for entity in entities:
        if entity.kind != "work":
            continue
        members = sorted((by_id[i] for i in entity.record_ids if i in by_id), key=crossmatch.posted)
        with_area = [r for r in members if found.get(r.record_id)]
        if len(with_area) > 1:
            skip.update(r.record_id for r in with_area[1:])
            copies += len(with_area) - 1

    count: Counter[str] = Counter()
    per_source: Counter[str] = Counter()
    total = 0
    for record_id, mine in found.items():
        if not mine or record_id in skip:
            continue
        total += 1
        per_source[by_id[record_id].source] += 1
        count.update(mine)
    order = sorted(count, key=lambda a: (-count[a], a))
    return {
        "areas.json": {
            "until": end.isoformat(),
            "total": total,
            "known": len(areas.names),
            "areas": [[a, areas.names[a], count[a]] for a in order],
            "sources": [
                [sources[k].name if k in sources else k, n]
                for k, n in sorted(per_source.items(), key=lambda i: (-i[1], i[0]))
            ],
            "copies": copies,
            "uncategorised": uncategorised,
            "notMathematics": not_mathematics,
            "unmatched": sorted(unmatched),
            "list": [[s, a, areas.names[a]] for s, a in sorted(areas.lefttosolve.items())],
        }
    }
