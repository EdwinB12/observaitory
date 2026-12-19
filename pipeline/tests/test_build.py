import json
from datetime import UTC, date, datetime
from pathlib import Path

from pipeline.build import build, daily_totals
from pipeline.config import load_sources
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


def test_withdrawn_result_counts_until_it_is_withdrawn() -> None:
    records = [
        record("a", published_at=utc(1)),
        record("b", published_at=utc(2), status="withdrawn", withdrawn_at=utc(4)),
        record("c", published_at=utc(3), kind="follow_up", parent_id="example:a"),
        record("d", published_at=utc(3), batch_size=400),
    ]
    days = [date(2026, 1, n) for n in range(1, 6)]
    assert daily_totals(records, days) == [1, 2, 3, 2, 2]
    # Starting later does not lose what came before.
    assert daily_totals(records, days[2:]) == [3, 2, 2]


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
    path = build(tmp_path, sources)
    assert path is not None
    data = json.loads(path.read_text())
    assert data["dates"] == ["2026-01-01", "2026-01-02", "2026-01-03"]
    assert data["sources"] == [
        {"name": "Example", "field": "Astronomy", "cumulative": [1, 1, 1]},
        {"name": "Other", "field": "Mathematics", "cumulative": [0, 1, 1]},
    ]


def test_nothing_is_built_before_a_full_day(tmp_path: Path) -> None:
    (tmp_path / "sources.yaml").write_text(SOURCES)
    sources = load_sources(tmp_path / "sources.yaml")
    assert build(tmp_path, sources) is None
    write_snapshot(tmp_path, "example", [record("a", published_at=utc(5))], utc(5))
    save_run(tmp_path, "example", utc(5))
    assert build(tmp_path, sources) is None
