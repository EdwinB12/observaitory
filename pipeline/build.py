"""Turn the stored records into the small JSON files the site is built from (spec.md §7)."""

import json
from collections import Counter
from collections.abc import Iterable, Mapping
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import yaml

from pipeline import crossmatch
from pipeline.config import Source
from pipeline.records import Record
from pipeline.store import load_contributors, load_runs, load_state

FIELD_NAMES = {
    "mathematics": "Mathematics",
    "theoretical_cs": "Theoretical computer science",
    "astronomy": "Astronomy",
    "physics": "Physics",
    "computer_science": "Computer science",
    "biology": "Biology",
    "statistics": "Statistics",
    "economics": "Economics",
    "electrical_engineering": "Electrical engineering",
    "finance": "Finance",
    "many": "Many fields",
}


def _day(time: datetime) -> date:
    return time.astimezone(UTC).date()


COUNTED = ("result", "follow_up")


def daily_totals(records: Iterable[Record], days: list[date]) -> list[int]:
    """Return the number of contributions at the end of each day (spec §5.1).

    Results and follow-ups both count, from their publication until they are withdrawn or removed.
    """
    change: Counter[date] = Counter()
    for record in records:
        if record.kind not in COUNTED:
            continue
        change[_published(record)] += 1
        if record.withdrawn_at:
            change[_day(record.withdrawn_at)] -= 1
    total = sum(n for day, n in change.items() if day < days[0])
    totals = []
    for day in days:
        total += change[day]
        totals.append(total)
    return totals


def last_full_day(runs: Iterable[datetime]) -> date:
    """Return the last day every run covers. The day of a run is still in progress."""
    return min(map(_day, runs)) - timedelta(days=1)


def _published(record: Record) -> date:
    return _day(record.published_at or record.fetched_at)


def _counts_on(record: Record, day: date) -> bool:
    ended = record.withdrawn_at and _day(record.withdrawn_at) <= day
    return _published(record) <= day and not ended


def _days(start: date, end: date) -> list[date]:
    return [start + timedelta(days=n) for n in range((end - start).days + 1)]


def contributors_on(counts: Mapping[date, int], end: date) -> int | None:
    """Return the number of contributors at the end of `end`, or None if not counted by then."""
    known = [day for day in counts if day <= end]
    return counts[max(known)] if known else None


EVENTS = Path(__file__).parents[1] / "data" / "events.yaml"
EVENT_KINDS = {"model", "milestone", "tool", "counting"}


def load_events(path: Path = EVENTS) -> list[dict[str, str]]:
    """Read the AI news events chosen by the maintainer (spec §5.5), oldest first."""
    if not path.exists():
        return []
    events = []
    for event in yaml.safe_load(path.read_text(encoding="utf-8")) or []:
        if event["kind"] not in EVENT_KINDS:
            raise ValueError(f"unknown event kind {event['kind']!r} in {path.name}")
        events.append(
            {
                "date": date.fromisoformat(str(event["date"])).isoformat(),
                "kind": event["kind"],
                "title": event["title"],
                "url": event["url"],
            }
        )
    return sorted(events, key=lambda e: e["date"])


def overview(
    sources: Mapping[str, Source],
    states: Mapping[str, list[Record]],
    end: date,
    contributors: Mapping[str, Mapping[date, int]] | None = None,
    events: Iterable[Mapping[str, str]] = (),
    fetched_at: datetime | None = None,
) -> dict[str, Any] | None:
    """Return the data of the front page, or None if nothing was published by `end`.

    `fetched_at` is the latest run of any source, shown as the data's freshness."""
    published = [_published(r) for rs in states.values() for r in rs if r.kind in COUNTED]
    if not published or min(published) > end:
        return None
    days = _days(min(published), end)
    return {
        "snapshot": end.isoformat(),
        **({"fetchedAt": fetched_at.isoformat()} if fetched_at else {}),
        "dates": [day.isoformat() for day in days],
        "sources": [
            {
                "key": key,
                "name": sources[key].name,
                "field": FIELD_NAMES[sources[key].field],
                "cumulative": daily_totals(records, days),
            }
            | (
                {"contributors": n}
                if (n := contributors_on((contributors or {}).get(key, {}), end)) is not None
                else {}
            )
            for key, records in states.items()
        ],
        "events": [dict(e) for e in events if e["date"] <= end.isoformat()],
        "crossmatchedProblems": 0,
        "crossmatches": [],
    }


LATEST = 10


def events_for(events: Iterable[Mapping[str, str]], start: date, end: date) -> list[dict[str, str]]:
    """The events from `start` to `end`, and the last one before `start`, oldest first."""
    ordered = sorted(events, key=lambda e: e["date"])
    before = [e for e in ordered if e["date"] < start.isoformat()]
    during = [e for e in ordered if start.isoformat() <= e["date"] <= end.isoformat()]
    return [dict(e) for e in before[-1:] + during]


def source_page(
    source: Source,
    records: list[Record],
    contributors: Mapping[date, int],
    end: date,
    run: datetime,
    events: Iterable[Mapping[str, str]] = (),
) -> dict[str, Any] | None:
    """Return the data of one source's page, or None if nothing was published by `end`."""
    published = [_published(r) for r in records if r.kind in COUNTED]
    if not published or min(published) > end:
        return None
    days = _days(min(published), end)
    new = {
        kind: Counter(_published(r) for r in records if r.kind == kind)
        for kind in ("result", "follow_up")
    }
    results = [r for r in records if r.kind == "result" and _counts_on(r, end)]
    follow_ups = [r for r in records if r.kind == "follow_up" and _counts_on(r, end)]
    per_result = Counter(r.parent_id for r in follow_ups)
    # A follow-up is about what it follows up, so it takes that area when it has none.
    by_id = {r.record_id: r for r in records}

    def area(r: Record) -> str | None:
        parent = by_id.get(r.parent_id) if r.parent_id else None
        return r.subfield or (parent.subfield if parent else None)

    latest = sorted(results, key=lambda r: (r.published_at or r.fetched_at, r.record_id))
    return {
        "key": source.key,
        "name": source.name,
        "field": FIELD_NAMES[source.field],
        "homepage": source.homepage,
        "about": source.about,
        "counting": source.counting,
        "licence": source.licence,
        "areas": source.areas,
        "snapshot": end.isoformat(),
        "fetchedAt": run.isoformat(),
        "dates": [day.isoformat() for day in days],
        "cumulative": daily_totals(records, days),
        "events": events_for(events, days[0], end),
        # Everything published on a day, even if withdrawn since, so past days never change.
        "newResults": [new["result"][day] for day in days],
        "newFollowUps": [new["follow_up"][day] for day in days],
        # Withdrawn by their authors or removed from the source.
        "withdrawn": sum(day <= end for day in published) - len(results) - len(follow_ups),
        "followUps": len(follow_ups),
        "contributors": [
            {"date": day.isoformat(), "count": contributors[day]}
            for day in sorted(contributors)
            if day <= end
        ],
        # Contributions still without a category get a bar of their own, so the figure adds up.
        "withoutCategory": sum(not area(r) for r in results + follow_ups),
        "subfields": [
            {"name": name, "count": count}
            for name, count in Counter(
                area(r) for r in results + follow_ups if area(r)
            ).most_common()
        ],
        "latest": [
            {
                "title": r.title,
                "url": r.url,
                "date": _published(r).isoformat(),
                "followUps": per_result[r.record_id],
            }
            for r in latest[: -LATEST - 1 : -1]
        ],
    }


def _write(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")


def build(root: Path, sources: Mapping[str, Source]) -> None:
    """Write the files for the site from everything stored under `root`."""
    runs = {key: run for key, run in load_runs(root).items() if key in sources}
    if not runs:
        return
    end = last_full_day(runs.values())
    states = {key: list(load_state(root, key).values()) for key in sources if key in runs}
    contributors = {key: load_contributors(root, key) for key in states}
    events = load_events()
    if data := overview(sources, states, end, contributors, events, max(runs.values())):
        _write(root / "aggregates" / "overview.json", data)
    for key, records in states.items():
        if data := source_page(sources[key], records, contributors[key], end, runs[key], events):
            _write(root / "aggregates" / "sources" / f"{key}.json", data)
    # The crossmatch registry: works and problems found on two or more sources (spec §6).
    registry = root / "registry" / "entities.parquet"
    registry.parent.mkdir(parents=True, exist_ok=True)
    crossmatch.to_frame(
        crossmatch.match(r for records in states.values() for r in records)
    ).write_parquet(registry)
