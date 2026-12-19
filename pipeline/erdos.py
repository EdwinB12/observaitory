"""The files of the Erdős board (spec.md §8.4): which sources have work on each Erdős problem,
and the list of that work, loaded by the page when a problem is chosen.

Only where work was posted is recorded, never whether a problem is solved.
"""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from pipeline import crossmatch
from pipeline.build import _published
from pipeline.config import Source
from pipeline.records import Record

PER_FILE = 100  # problems in one works/<n>.json file


def problems(record: Record) -> set[int]:
    """The Erdős problems a record names, in its identifiers or its title."""
    return {
        int(key.split(":", 1)[1])
        for role, key in crossmatch.keys(record)
        if role == "problem" and key.startswith("erdos:")
    }


@dataclass
class _Line:
    """One line of a problem's list: a work, or the steps towards one open version."""

    record: Record
    follow_ups: int = 0
    steps: list[Record] = field(default_factory=list)


def files(
    sources: Mapping[str, Source],
    records: Iterable[Record],
    entities: Iterable[crossmatch.Entity],
    end: date,
) -> dict[str, Any]:
    """`board.json` and `works/<n>.json`, by path, for the active records up to `end`."""
    docs = [r for r in records if r.status == "active" and _published(r) <= end]
    by_id = {r.record_id: r for r in docs}
    order = lambda r: (_published(r), r.record_id)  # noqa: E731

    # Postings of the same work are listed once, under the first (spec §9).
    first_of: dict[str, str] = {}
    copies: dict[str, list[str]] = {}
    for entity in entities:
        members = [by_id[rid] for rid in entity.record_ids if rid in by_id]
        if entity.kind == "work" and len(members) > 1:
            first, *rest = sorted(members, key=order)
            copies[first.record_id] = [r.record_id for r in sorted(rest, key=order)]
            first_of.update({r.record_id: first.record_id for r in members})

    def top(record: Record) -> Record:
        """The result a follow-up belongs to, or the last follow-up whose parent we lack."""
        seen: set[str] = set()
        while record.kind == "follow_up" and record.parent_id in by_id:
            if record.parent_id in seen:
                break
            seen.add(record.parent_id)
            record = by_id[record.parent_id]
        return record

    keys = [key for key in sources if any(r.source == key for r in docs)]
    counts: dict[int, dict[str, list[int]]] = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    first: dict[int, Record] = {}
    lines: dict[int, dict[str, _Line]] = defaultdict(dict)
    for record in docs:
        named = problems(record)
        if not named:
            continue
        root = top(record)
        for n in named:
            tally = counts[n][record.source]
            tally[0] += 1
            tally[1] += record.kind == "follow_up"
            if n not in first or order(record) < order(first[n]):
                first[n] = record
            if root.kind == "result":
                key = first_of.get(root.record_id, root.record_id)
                line = lines[n].setdefault(key, _Line(by_id[key]))
                line.follow_ups += record.kind == "follow_up"
            else:
                # Steps towards a version of the problem with no accepted result yet.
                key = root.parent_id or root.record_id
                line = lines[n].setdefault(key, _Line(record))
                line.steps.append(record)

    board = {
        "until": end.isoformat(),
        "sources": [{"key": k, "name": sources[k].name} for k in keys],
        "last": max(counts, default=0),
        "problems": [
            [
                n,
                _published(first[n]).isoformat(),
                keys.index(first[n].source),
                sorted(
                    ([keys.index(s), c, f] for s, (c, f) in counts[n].items()),
                    key=lambda x: (-x[1], x[0]),
                ),
            ]
            for n in sorted(counts)
        ],
    }

    def row(key: str, line: _Line) -> list[Any]:
        if line.steps:
            latest = max(line.steps, key=order)
            name = key.split(":", 1)[1] if ":" in key else key
            return [name, latest.url, keys.index(latest.source), _published(latest).isoformat(),
                    len(line.steps), [], 1]  # fmt: skip
        r = line.record
        also = [[keys.index(by_id[c].source), by_id[c].url] for c in copies.get(key, [])]
        return [r.title, r.url, keys.index(r.source), _published(r).isoformat(),
                line.follow_ups, also, 0]  # fmt: skip

    works: dict[str, dict[str, list[list[Any]]]] = defaultdict(dict)
    for n, problem_lines in sorted(lines.items()):
        rows = [row(key, line) for key, line in problem_lines.items()]
        rows.sort(key=lambda x: (x[3], x[0]), reverse=True)
        works[f"works/{n // PER_FILE}.json"][str(n)] = rows
    return {"board.json": board, **works}
