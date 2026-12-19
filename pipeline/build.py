"""Turn the stored records into the small JSON files the site is built from (spec.md §7)."""

import json
from collections import Counter
from collections.abc import Iterable, Mapping
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import yaml

from pipeline import ai_models, crossmatch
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
    "medicine": "Medicine",
    "chemistry": "Chemistry",
    "materials_science": "Materials science",
    "archaeology": "Archaeology",
    "neuroscience": "Neuroscience",
    "many": "Many fields",
}


def _day(time: datetime) -> date:
    return time.astimezone(UTC).date()


COUNTED = ("result", "follow_up")
AI_MODELS = ai_models.CATALOGUE_FILE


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
    entities: Iterable[crossmatch.Entity] = (),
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
        **_crossmatches(sources, states, entities),
    }


LATEST_MATCHES = 8


def _crossmatches(
    sources: Mapping[str, Source],
    states: Mapping[str, list[Record]],
    entities: Iterable[crossmatch.Entity],
) -> dict[str, Any]:
    """The problems found on two or more sources, latest match first (spec §8.1)."""
    by_id = {r.record_id: r for rs in states.values() for r in rs}
    problems = [e for e in entities if e.kind == "problem"]

    def matched_on(entity: crossmatch.Entity) -> date:
        # The day a second source first addressed it, which made it a crossmatch.
        firsts: dict[str, date] = {}
        for rid in entity.record_ids:
            record = by_id[rid]
            firsts.setdefault(record.source, _published(record))
        return sorted(firsts.values())[1]

    latest = sorted(problems, key=lambda e: (matched_on(e), e.key), reverse=True)
    items = []
    for entity in latest[:LATEST_MATCHES]:
        first = by_id[entity.first_record_id]
        order = list(dict.fromkeys(by_id[rid].source for rid in entity.record_ids))
        items.append(
            {
                "key": entity.key,
                "label": entity.label,
                "field": FIELD_NAMES[entity.field],
                "sources": [sources[key].name for key in order],
                "first": {
                    "source": sources[first.source].name,
                    "date": _published(first).isoformat(),
                },
            }
        )
    return {"crossmatchedProblems": len(problems), "crossmatches": items}


def across_sources(
    key: str, sources: Mapping[str, Source], entities: Iterable[crossmatch.Entity]
) -> dict[str, Any]:
    """How one source's results meet other sources: copies of works, and shared problems."""
    copies: Counter[str] = Counter()
    problems = first = 0
    for entity in entities:
        own = [rid for rid in entity.record_ids if rid.split(":", 1)[0] == key]
        if not own:
            continue
        if entity.kind == "work":
            for other in {rid.split(":", 1)[0] for rid in entity.record_ids} - {key}:
                copies[sources[other].name] += len(own)
        else:
            problems += 1
            first += entity.first_record_id.split(":", 1)[0] == key
    return {
        "copies": [{"source": name, "count": n} for name, n in copies.most_common()],
        "sharedProblems": problems,
        "firstOnProblems": first,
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
    across: Mapping[str, Any] | None = None,
    catalogue: ai_models.Catalogue | None = None,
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
        **({"acrossSources": dict(across)} if across else {}),
        **(
            {"declaredAi": ai | {"where": source.ai}}
            if catalogue and (ai := declared_ai(results + follow_ups, catalogue))
            else {}
        ),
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


def declared_ai(records: Iterable[Record], catalogue: ai_models.Catalogue) -> dict[str, Any] | None:
    """Contributions by the models and tools they name (spec §7.1), or None if none names any.

    A contribution naming two counts for each. One naming an AI the list does not know counts as
    "Other" among the models. Of those naming no model (or tool), some still say AI was used
    (`noModel`, `noTool`) and the rest mention no AI at all (`noAi`)."""
    models: Counter[tuple[str, str]] = Counter()
    tools: Counter[tuple[str, str]] = Counter()
    no_model = no_tool = no_ai = other = total = stated = 0
    for record in records:
        total += 1
        found = ai_models.classify(catalogue, record.ai_models or [])
        stated += bool(found.names) or found.unknown
        kinds = {n.kind for n in found.names}
        models.update((n.name, n.company) for n in found.names if n.kind == "model")
        tools.update((n.name, n.company) for n in found.names if n.kind == "tool")
        other += found.unknown
        mentioned = (
            bool(found.names) or found.unknown or ai_models.NOT_NAMED in (record.ai_models or [])
        )
        no_ai += not mentioned
        no_model += mentioned and "model" not in kinds and not found.unknown
        no_tool += mentioned and "tool" not in kinds
    if not models and not tools and not other:
        return None

    def bars(counts: Counter[tuple[str, str]]) -> list[dict[str, Any]]:
        return [
            {"name": name, "company": company, "count": count}
            for (name, company), count in sorted(counts.items(), key=lambda i: (-i[1], i[0]))
        ]

    return {
        "total": total,
        "stated": stated,
        "models": bars(models),
        "tools": bars(tools),
        "other": other,
        "noModel": no_model,
        "noTool": no_tool,
        "noAi": no_ai,
    }


def _write(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")


def build(root: Path, sources: Mapping[str, Source]) -> None:
    """Write the files for the site from everything stored under `root`.

    A disabled source is left out, and its page removed; its snapshots stay (spec.md §4)."""
    for key, source in sources.items():
        if not source.enabled:
            (root / "aggregates" / "sources" / f"{key}.json").unlink(missing_ok=True)
    sources = {key: source for key, source in sources.items() if source.enabled}
    runs = {key: run for key, run in load_runs(root).items() if key in sources}
    if not runs:
        return
    end = last_full_day(runs.values())
    states = {key: list(load_state(root, key).values()) for key in sources if key in runs}
    contributors = {key: load_contributors(root, key) for key in states}
    events = load_events()
    # Works and problems found on two or more sources (spec §6), up to the last full day.
    overrides = crossmatch.load_overrides(root / "overrides.yaml")
    counted = [r for rs in states.values() for r in rs if _published(r) <= end]
    entities = crossmatch.match(counted, overrides)
    fetched = max(runs.values())
    if data := overview(sources, states, end, contributors, events, fetched, entities):
        _write(root / "aggregates" / "overview.json", data)
    catalogue = ai_models.load(AI_MODELS) if AI_MODELS.exists() else None
    for key, records in states.items():
        across = across_sources(key, sources, entities)
        page = source_page(
            sources[key], records, contributors[key], end, runs[key], events, across, catalogue
        )
        if page:
            _write(root / "aggregates" / "sources" / f"{key}.json", page)
    registry = root / "registry" / "entities.parquet"
    registry.parent.mkdir(parents=True, exist_ok=True)
    crossmatch.to_frame(entities).write_parquet(registry)
    # Close titles, for a person to accept or reject in overrides.yaml (spec §6.2).
    crossmatch.proposals(counted, entities, overrides).write_parquet(
        registry.parent / "proposals.parquet"
    )
