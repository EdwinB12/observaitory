"""Turn the stored records into the small JSON files the site is built from (spec.md §7)."""

import json
from collections import Counter
from collections.abc import Iterable, Mapping
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

from pipeline.config import Source
from pipeline.records import Record
from pipeline.store import load_runs, load_state

FIELD_NAMES = {
    "mathematics": "Mathematics",
    "theoretical_cs": "Theoretical computer science",
    "astronomy": "Astronomy",
    "physics": "Physics",
}


def _day(time: datetime) -> date:
    return time.astimezone(UTC).date()


def daily_totals(records: Iterable[Record], days: list[date]) -> list[int]:
    """Return the number of results at the end of each day.

    A result counts from its publication until it is withdrawn or removed. Follow-ups do not count.
    """
    change: Counter[date] = Counter()
    for record in records:
        if record.kind != "result":
            continue
        change[_day(record.published_at or record.fetched_at)] += 1
        if record.withdrawn_at:
            change[_day(record.withdrawn_at)] -= 1
    total = sum(n for day, n in change.items() if day < days[0])
    totals = []
    for day in days:
        total += change[day]
        totals.append(total)
    return totals


def overview(
    sources: Mapping[str, Source],
    states: Mapping[str, Iterable[Record]],
    runs: Mapping[str, datetime],
) -> dict[str, Any] | None:
    """Return the data of the front page, or None if no full day is covered yet."""
    keys = [key for key in sources if key in runs]
    if not keys:
        return None
    # The day of a run is still in progress, so the last full day is the one before.
    end = min(_day(runs[key]) for key in keys) - timedelta(days=1)
    published = [
        _day(r.published_at or r.fetched_at)
        for key in keys
        for r in states[key]
        if r.kind == "result"
    ]
    start = min(published, default=end)
    if start > end:
        return None
    days = [start + timedelta(days=n) for n in range((end - start).days + 1)]
    return {
        "snapshot": end.isoformat(),
        "dates": [day.isoformat() for day in days],
        "sources": [
            {
                "name": sources[key].name,
                "field": FIELD_NAMES[sources[key].field],
                "cumulative": daily_totals(states[key], days),
            }
            for key in keys
        ],
        "events": [],
        "crossmatchedProblems": 0,
        "crossmatches": [],
    }


def build(root: Path, sources: Mapping[str, Source]) -> Path | None:
    """Write `aggregates/overview.json` from everything stored under `root`."""
    runs = load_runs(root)
    states = {key: list(load_state(root, key).values()) for key in sources if key in runs}
    data = overview(sources, states, runs)
    if data is None:
        return None
    path = root / "aggregates" / "overview.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")
    return path
