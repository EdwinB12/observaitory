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
SHOWN = 5  # follow-ups listed under a line at once; the others are loaded when asked for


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
    follow_ups: list[Record] = field(default_factory=list)
    steps: bool = False


def files(
    sources: Mapping[str, Source],
    records: Iterable[Record],
    entities: Iterable[crossmatch.Entity],
    end: date,
) -> dict[str, Any]:
    """`board.json`, `works/<n>.json` and `follow-ups/<problem>.json`, by path, for the active
    records up to `end`."""
    docs = [r for r in records if r.status == "active" and _published(r) <= end]
    by_id = {r.record_id: r for r in docs}

    # Postings of the same work are listed once, under the first (spec §9).
    first_of: dict[str, str] = {}
    copies: dict[str, list[str]] = {}
    for entity in entities:
        members = [by_id[rid] for rid in entity.record_ids if rid in by_id]
        if entity.kind == "work" and len(members) > 1:
            first, *rest = sorted(members, key=crossmatch.posted)
            copies[first.record_id] = [r.record_id for r in sorted(rest, key=crossmatch.posted)]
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
    earliest: dict[int, date] = {}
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
            earliest[n] = min(_published(record), earliest.get(n, date.max))
            if root.kind == "result":
                key = first_of.get(root.record_id, root.record_id)
                line = lines[n].setdefault(key, _Line(by_id[key]))
                if record.kind == "follow_up":
                    line.follow_ups.append(record)
            else:
                # Steps towards a version of the problem with no accepted result yet.
                key = root.parent_id or root.record_id
                line = lines[n].setdefault(key, _Line(record, steps=True))
                line.follow_ups.append(record)

    board = {
        "until": end.isoformat(),
        "sources": [{"key": k, "name": sources[k].name, "steps": sources[k].steps} for k in keys],
        "last": max(counts, default=0),
        "problems": [
            [
                n,
                earliest[n].isoformat(),
                sorted(
                    ([keys.index(s), c, f] for s, (c, f) in counts[n].items()),
                    key=lambda x: (-x[1], x[0]),
                ),
            ]
            for n in sorted(counts)
        ],
    }

    def short(r: Record) -> list[Any]:
        return [r.title, r.url, keys.index(r.source), _published(r).isoformat()]

    def row(key: str, line: _Line) -> list[Any]:
        """One line: title, link, source, day, number of follow-ups, copies, whether it stands for
        steps, and its follow-ups, oldest first (only the first ones, once written)."""
        below = [short(r) for r in sorted(line.follow_ups, key=crossmatch.posted)]
        if line.steps:
            latest = max(line.follow_ups, key=crossmatch.posted)
            name = key.split(":", 1)[1] if ":" in key else key
            return [name, *short(latest)[1:], len(below), [], 1, below]
        r = line.record
        also = [[keys.index(by_id[c].source), by_id[c].url] for c in copies.get(key, [])]
        return [*short(r), len(below), also, 0, below]

    works: dict[str, dict[str, list[list[Any]]]] = defaultdict(dict)
    others: dict[str, dict[str, list[list[Any]]]] = {}
    for n, problem_lines in sorted(lines.items()):
        rows = [row(key, line) for key, line in problem_lines.items()]
        rows.sort(key=lambda x: (x[3], x[0]), reverse=True)
        # By the line's place in the list.
        if rest := {str(i): x[7][SHOWN:] for i, x in enumerate(rows) if len(x[7]) > SHOWN}:
            others[f"follow-ups/{n}.json"] = rest
        works[f"works/{n // PER_FILE}.json"][str(n)] = [[*x[:7], x[7][:SHOWN]] for x in rows]
    return {"board.json": board, **works, **others}
