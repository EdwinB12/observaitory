from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from pipeline.records import from_frame, to_frame
from pipeline.store import (
    find_changes,
    known_fingerprints,
    load_contributors,
    load_runs,
    load_state,
    save_contributors,
    save_run,
    write_snapshot,
)
from pipeline.tests.factory import record, utc


def test_records_survive_a_round_trip() -> None:
    records = [
        record(
            "a",
            batch_size=3,
            identifiers=["TIC 1"],
            ai_models=["Claude"],
            position=[10.5, -2.25],
            objects=[[1.0, 2.0], [3.0, -4.0]],
        ),
        record("b", status="withdrawn", withdrawn_at=utc(5)),
        record("c", kind="follow_up", parent_id="example:a", published_at=None),
    ]
    assert from_frame(to_frame(records)) == records


def test_older_snapshots_read_later_fields_as_empty() -> None:
    old = to_frame([record("a")]).drop("position", "objects")
    (read,) = from_frame(old)
    assert read.position is None and read.objects == []


@pytest.mark.parametrize(
    "changes",
    [
        {"published_at": datetime(2026, 1, 1, tzinfo=timezone(timedelta(hours=1)))},
        {"published_at": datetime(2026, 1, 1)},
        {"status": "withdrawn"},
        {"withdrawn_at": utc(2)},
        {"kind": "follow_up"},
    ],
)
def test_inconsistent_records_are_rejected(changes: dict[str, object]) -> None:
    with pytest.raises(ValueError, match="example:a"):
        record("a", **changes)


def test_state_is_rebuilt_from_changes_in_order(tmp_path: Path) -> None:
    edited = record("a", title="new title", fingerprint="v2")
    write_snapshot(tmp_path, "example", [record("a"), record("b")], utc(10))
    write_snapshot(tmp_path, "example", [edited], utc(11))
    assert load_state(tmp_path, "example") == {"example:a": edited, "example:b": record("b")}


def test_many_runs_on_one_day_keep_every_file(tmp_path: Path) -> None:
    for run in range(1, 12):
        write_snapshot(tmp_path, "example", [record("a", title=str(run))], utc(10))
    assert len(list(tmp_path.glob("snapshots/2026-01-10/*.parquet"))) == 11
    assert load_state(tmp_path, "example")["example:a"].title == "11"


def test_sources_with_similar_names_do_not_mix(tmp_path: Path) -> None:
    write_snapshot(tmp_path, "example", [record("a")], utc(10))
    write_snapshot(tmp_path, "example_two", [record("b")], utc(10))
    assert list(load_state(tmp_path, "example")) == ["example:a"]


def test_nothing_is_written_without_changes(tmp_path: Path) -> None:
    assert write_snapshot(tmp_path, "example", [], utc(10)) is None
    assert list(tmp_path.iterdir()) == []


def test_missing_record_is_marked_as_removed() -> None:
    state = {"example:a": record("a"), "example:b": record("b")}
    (gone,) = find_changes(state, {"example:a": "v1"}, [], utc(12))
    assert (gone.record_id, gone.status, gone.withdrawn_at) == ("example:b", "removed", utc(12))


def test_removal_keeps_an_earlier_withdrawal_date() -> None:
    state = {"example:a": record("a", status="withdrawn", withdrawn_at=utc(5))}
    (gone,) = find_changes(state, {}, [], utc(12))
    assert (gone.status, gone.withdrawn_at) == ("removed", utc(5))


def test_removed_record_is_reported_once_and_can_return() -> None:
    state = {"example:a": record("a", status="removed", withdrawn_at=utc(5))}
    assert find_changes(state, {}, [], utc(12)) == []
    assert known_fingerprints(state) == {}


def test_runs_are_remembered_per_source(tmp_path: Path) -> None:
    save_run(tmp_path, "one", utc(10))
    save_run(tmp_path, "two", utc(11))
    save_run(tmp_path, "one", utc(12))
    assert load_runs(tmp_path) == {"one": utc(12), "two": utc(11)}


def test_contributor_counts_continue_the_history_without_a_jump(tmp_path: Path) -> None:
    def day(n: int) -> date:
        return date(2026, 1, n)

    history = {day(1): 3, day(2): 5, day(3): 6}
    # The source says 9 where we count 6, on the day in progress.
    save_contributors(tmp_path, "example", 9, history, utc(3))
    assert load_contributors(tmp_path, "example") == {day(1): 3, day(2): 5}
    save_contributors(tmp_path, "example", 11, {}, utc(4))
    save_contributors(tmp_path, "example", 14, {}, utc(4))
    save_contributors(tmp_path, "example", None, {}, utc(5))
    assert load_contributors(tmp_path, "example") == {day(1): 3, day(2): 5, day(3): 8}
