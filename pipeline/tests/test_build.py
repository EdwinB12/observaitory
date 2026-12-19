import json
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from pipeline import ai_models
from pipeline.build import (
    across_sources,
    build,
    contributors_on,
    daily_totals,
    declared_ai,
    events_for,
    load_events,
    overview,
    source_page,
)
from pipeline.config import load_sources
from pipeline.crossmatch import match
from pipeline.records import Record
from pipeline.store import save_run, write_snapshot
from pipeline.tests.factory import record, utc

SOURCES = """
example:
  name: Example
  adapter: example
  field: astronomy
  homepage: https://example.org
  enabled: true
other:
  name: Other
  adapter: other
  field: mathematics
  homepage: https://example.org
  enabled: true
"""


def test_contributions_count_until_withdrawn_and_include_follow_ups() -> None:
    records = [
        record("a", published_at=utc(1)),
        record("b", published_at=utc(2), status="withdrawn", withdrawn_at=utc(4)),
        record("c", published_at=utc(3), kind="follow_up", parent_id="example:a"),
        record("d", published_at=utc(3), batch_size=400),
    ]
    days = [date(2026, 1, n) for n in range(1, 6)]
    # The follow-up c counts too (spec §5.1).
    assert daily_totals(records, days) == [1, 2, 4, 3, 3]
    # Starting later does not lose what came before.
    assert daily_totals(records, days[2:]) == [4, 3, 3]


def test_days_are_utc_days() -> None:
    late = datetime.fromisoformat("2026-01-01T20:00:00-05:00").astimezone(UTC)
    days = [date(2026, 1, 1), date(2026, 1, 2)]
    assert daily_totals([record("a", published_at=late)], days) == [0, 1]


def test_overview_stops_at_the_last_full_day_of_every_source(tmp_path: Path) -> None:
    (tmp_path / "sources.yaml").write_text(SOURCES)
    sources = load_sources(tmp_path / "sources.yaml")
    write_snapshot(tmp_path, "example", [record("a"), record("b", published_at=utc(4))], utc(5))
    write_snapshot(tmp_path, "other", [record("c", published_at=utc(2))], utc(4))
    save_run(tmp_path, "example", utc(5))
    save_run(tmp_path, "other", utc(4))
    build(tmp_path, sources)
    data = json.loads((tmp_path / "aggregates/overview.json").read_text())
    assert data["dates"] == ["2026-01-01", "2026-01-02", "2026-01-03"]
    assert data["sources"] == [
        {"key": "example", "name": "Example", "field": "Astronomy", "cumulative": [1, 1, 1]},
        {"key": "other", "name": "Other", "field": "Mathematics", "cumulative": [0, 1, 1]},
    ]


def test_a_disabled_source_is_left_out(tmp_path: Path) -> None:
    (tmp_path / "sources.yaml").write_text(SOURCES)
    sources = load_sources(tmp_path / "sources.yaml")
    for key in ("example", "other"):
        write_snapshot(tmp_path, key, [record("a", source=key, record_id=f"{key}:a")], utc(5))
        save_run(tmp_path, key, utc(5))
    build(tmp_path, sources)
    assert (tmp_path / "aggregates/sources/other.json").exists()
    disabled = SOURCES.rpartition("enabled: true")
    (tmp_path / "sources.yaml").write_text(disabled[0] + "enabled: false" + disabled[2])
    build(tmp_path, load_sources(tmp_path / "sources.yaml"))
    data = json.loads((tmp_path / "aggregates/overview.json").read_text())
    assert [s["key"] for s in data["sources"]] == ["example"]
    assert not (tmp_path / "aggregates/sources/other.json").exists()
    assert any((tmp_path / "snapshots").rglob("other*.parquet"))


def test_nothing_is_built_before_a_full_day(tmp_path: Path) -> None:
    (tmp_path / "sources.yaml").write_text(SOURCES)
    sources = load_sources(tmp_path / "sources.yaml")
    build(tmp_path, sources)
    write_snapshot(tmp_path, "example", [record("a", published_at=utc(5))], utc(5))
    save_run(tmp_path, "example", utc(5))
    build(tmp_path, sources)
    assert not (tmp_path / "aggregates").exists()


def test_source_page(tmp_path: Path) -> None:
    (tmp_path / "sources.yaml").write_text(SOURCES)
    source = load_sources(tmp_path / "sources.yaml")["example"]
    records = [
        record("a", subfield="Stars"),
        record("b", subfield="Stars", published_at=utc(2)),
        record("gone", published_at=utc(2), status="withdrawn", withdrawn_at=utc(3)),
        record("c", kind="follow_up", parent_id="example:a", published_at=utc(2)),
        record("d", kind="follow_up", parent_id="example:a", published_at=utc(3)),
        record("today", published_at=utc(4)),
    ]
    counts = {date(2026, 1, 1): 2, date(2026, 1, 3): 5, date(2026, 1, 4): 9}
    page = source_page(source, records, counts, date(2026, 1, 3), utc(4))
    assert page is not None
    assert page["cumulative"] == [1, 4, 4]
    assert page["newResults"] == [1, 2, 0]
    assert page["newFollowUps"] == [0, 1, 1]
    assert page["withdrawn"] == 1
    assert page["followUps"] == 2
    assert [c["count"] for c in page["contributors"]] == [2, 5]
    # Follow-ups c and d follow up a, so they take its area.
    assert page["subfields"] == [{"name": "Stars", "count": 4}]
    # "today" has no category; "gone" was withdrawn, so it is not counted.
    assert page["withoutCategory"] == 0
    assert [(r["title"], r["followUps"]) for r in page["latest"]] == [("b", 0), ("a", 2)]


def test_contributors_on_takes_the_last_count_up_to_the_day() -> None:
    counts = {date(2026, 1, 1): 3, date(2026, 1, 3): 7}
    assert contributors_on(counts, date(2026, 1, 2)) == 3
    assert contributors_on(counts, date(2026, 1, 5)) == 7
    assert contributors_on(counts, date(2025, 12, 31)) is None


def test_events_are_read_oldest_first(tmp_path: Path) -> None:
    path = tmp_path / "events.yaml"
    path.write_text(
        """
- date: 2026-11-17
  kind: model
  title: Later
  url: https://example.org/later
- date: 2026-05-20
  kind: milestone
  title: Earlier
  url: https://example.org/earlier
""",
        encoding="utf-8",
    )
    assert [e["title"] for e in load_events(path)] == ["Earlier", "Later"]
    assert load_events(path)[0]["date"] == "2026-05-20"
    assert load_events(tmp_path / "none.yaml") == []


def test_unknown_event_kind_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "events.yaml"
    path.write_text("- {date: 2026-01-01, kind: rumour, title: X, url: https://x}\n")
    with pytest.raises(ValueError, match="rumour"):
        load_events(path)


def test_overview_leaves_out_events_after_the_last_day(tmp_path: Path) -> None:
    (tmp_path / "sources.yaml").write_text(SOURCES)
    sources = load_sources(tmp_path / "sources.yaml")
    states = {"example": [record("a", published_at=utc(1))]}
    events = [
        {"date": "2025-12-20", "kind": "model", "title": "Before", "url": "https://x"},
        {"date": "2026-01-09", "kind": "model", "title": "After", "url": "https://x"},
    ]
    data = overview(sources, states, date(2026, 1, 3), events=events)
    assert data is not None
    assert [e["title"] for e in data["events"]] == ["Before"]


def test_a_source_page_has_its_events_and_the_one_before() -> None:
    events = [
        {"date": d, "kind": "model", "title": d, "url": "https://example.org"}
        for d in ("2025-11-01", "2025-12-20", "2026-01-02", "2026-02-01")
    ]
    kept = events_for(events, date(2026, 1, 1), date(2026, 1, 3))
    assert [e["date"] for e in kept] == ["2025-12-20", "2026-01-02"]
    assert events_for(events[3:], date(2026, 1, 1), date(2026, 1, 3)) == []


def test_the_front_page_says_when_the_data_was_fetched(tmp_path: Path) -> None:
    (tmp_path / "sources.yaml").write_text(SOURCES)
    sources = load_sources(tmp_path / "sources.yaml")
    states = {"example": [record("a", published_at=utc(1))]}
    data = overview(sources, states, date(2026, 1, 3), fetched_at=utc(4))
    assert data is not None and data["fetchedAt"] == utc(4).isoformat()
    assert "fetchedAt" not in (overview(sources, states, date(2026, 1, 3)) or {})


def test_across_sources_counts_copies_and_shared_problems() -> None:
    def at(source: str, source_id: str, **changes: object) -> Record:
        return record(
            source_id,
            record_id=f"{source}:{source_id}",
            source=source,
            source_id=source_id,
            **changes,
        )

    sources = load_sources(Path("sources.yaml"))
    entities = match(
        [
            at("hexagon", "2609.00001", published_at=utc(2)),
            at("aixiv", "1", identifiers=["original: https://hexagonmath.org/2609.00001"]),
            at("lefttosolve", "p", title="A000001", published_at=utc(1)),
            at("aixiv", "2", title="On A000001", published_at=utc(3)),
            at("palomar", "q", title="Erdős problem #5", published_at=utc(1)),
            at("aixiv", "3", title="Erdős Problem #5", published_at=utc(1, 6)),
        ]
    )
    assert across_sources("aixiv", sources, entities) == {
        "copies": [{"source": "Hexagon", "count": 1}],
        "sharedProblems": 2,
        "firstOnProblems": 1,
    }
    assert across_sources("hexagon", sources, entities)["copies"] == [
        {"source": "aiXiv", "count": 1}
    ]
    assert across_sources("skydex", sources, entities) == {
        "copies": [],
        "sharedProblems": 0,
        "firstOnProblems": 0,
    }


def test_front_page_lists_the_latest_problems_on_two_sources() -> None:
    def at(source: str, source_id: str, day: int, title: str) -> Record:
        rid = f"{source}:{source_id}"
        return record(
            source_id,
            record_id=rid,
            source=source,
            source_id=source_id,
            title=title,
            published_at=utc(day),
        )

    sources = load_sources(Path("sources.yaml"))
    states = {
        "lefttosolve": [
            at("lefttosolve", "a", 1, "A000001"),
            at("lefttosolve", "b", 2, "Erdős problem #7"),
        ],
        "aixiv": [at("aixiv", "c", 5, "A000001"), at("aixiv", "d", 3, "Erdős #7")],
    }
    entities = match(r for rs in states.values() for r in rs)
    data = overview(sources, states, date(2026, 1, 6), entities=entities)
    assert data is not None
    assert data["crossmatchedProblems"] == 2
    assert [m["key"] for m in data["crossmatches"]] == ["oeis:a000001", "erdos:7"]
    assert data["crossmatches"][0] == {
        "key": "oeis:a000001",
        "label": "OEIS A000001",
        "field": "Astronomy",
        "sources": ["Left to Solve", "aiXiv"],
        "first": {"source": "Left to Solve", "date": "2026-01-01"},
    }


def test_declared_ai_counts_models_and_tools_per_contribution() -> None:
    catalogue = ai_models.load()
    records = [
        record("a", ai_models=["claude-opus-5-5", "claude-code"]),
        record("b", ai_models=["gpt-6.2-sol", "codex", "claude-opus-5-5"]),
        record("c", ai_models=["Other AI"]),
        record("d", ai_models=["AI, not named"]),
        record("e"),
        record("f", ai_models=["codex"]),
    ]
    found = declared_ai(records, catalogue)
    assert found == {
        "total": 6,
        "stated": 4,
        "models": [
            {"name": "Claude Opus 5.5", "company": "Anthropic", "count": 2},
            {"name": "GPT-6.2 Sol", "company": "OpenAI", "count": 1},
        ],
        "tools": [
            {"name": "Codex", "company": "OpenAI", "count": 2},
            {"name": "Claude Code", "company": "Anthropic", "count": 1},
        ],
        "other": 1,
        # d says AI was used without naming it; f names only a tool.
        "noModel": 2,
        # c names an AI we do not know, d an unnamed one: neither names a tool.
        "noTool": 2,
        # e mentions no AI.
        "noAi": 1,
    }
    assert declared_ai([record("e")], catalogue) is None
