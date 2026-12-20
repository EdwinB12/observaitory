"""The files of the Erdős board (spec.md §8.4)."""

from pathlib import Path

from pipeline.crossmatch import match
from pipeline.erdos import files, problems
from pipeline.records import Record
from pipeline.tests.factory import utc
from pipeline.tests.test_search import at, sources


def board(tmp_path: Path, records: list[Record]) -> dict:
    return files(sources(tmp_path), records, match(records), utc(20).date())


def test_a_problem_is_named_in_the_title() -> None:
    assert problems(at("example", "a", title="On Erdős problem #7")) == {7}
    assert problems(at("example", "b", title="A sum-free set")) == set()


def test_the_board_counts_sources_and_dates_the_earliest_work(tmp_path: Path) -> None:
    records = [
        at("other", "late", title="Erdős problem #7, again", published_at=utc(5)),
        at("example", "early", title="Erdős problem #7", published_at=utc(2)),
        at("example", "more", title="Erdős problem #7: a bound", published_at=utc(3)),
        at("example", "twelve", title="Erdős problem #12", published_at=utc(4)),
        at(
            "example", "gone", title="Erdős problem #30", status="withdrawn", withdrawn_at=utc(6)
        ),  # fmt: skip
        at("example", "future", title="Erdős problem #40", published_at=utc(25)),
    ]
    out = board(tmp_path, records)
    data = out["board.json"]
    assert data["until"] == "2026-01-20"
    assert [s["key"] for s in data["sources"]] == ["example", "other"]
    # Withdrawn and later records are left out; the last number is the highest one addressed.
    assert data["last"] == 12
    assert data["problems"] == [
        [7, "2026-01-02", [[0, 2, 0], [1, 1, 0]]],
        [12, "2026-01-04", [[0, 1, 0]]],
    ]
    assert list(out) == ["board.json", "works/0.json"]


def test_the_first_posting_of_a_day_is_the_earliest_by_time(tmp_path: Path) -> None:
    same = {"identifiers": ["doi: 10.1234/abc"], "field": "mathematics"}
    title = "Erdős problem #7"
    records = [
        at("example", "afternoon", title=title, published_at=utc(3, 18), **same),
        at("other", "morning", title=title, published_at=utc(3, 9), **same),
    ]
    out = board(tmp_path, records)
    assert out["board.json"]["problems"] == [[7, "2026-01-03", [[0, 1, 0], [1, 1, 0]]]]
    (work,) = out["works/0.json"]["7"]
    assert (work[1], work[5]) == (
        "https://example.org/morning",
        [[0, "https://example.org/afternoon"]],
    )


def test_works_are_listed_newest_first_with_their_follow_ups_and_copies(tmp_path: Path) -> None:
    same = {"identifiers": ["doi: 10.1234/abc"], "field": "mathematics"}
    records = [
        at("example", "proof", title="Erdős problem #7", published_at=utc(2), **same),
        at("other", "copy", title="A copy", published_at=utc(3), **same),
        at(
            "example",
            "step",
            title="Step of Erdős problem #7",
            published_at=utc(4),
            kind="follow_up",
            parent_id="example:proof",
        ),  # fmt: skip
        at("example", "newer", title="Erdős problem #7 revisited", published_at=utc(6)),
    ]
    rows = board(tmp_path, records)["works/0.json"]["7"]
    assert rows == [
        ["Erdős problem #7 revisited", "https://example.org/newer", 0, "2026-01-06", 0, [], 0, []],
        [
            "Erdős problem #7",
            "https://example.org/proof",
            0,
            "2026-01-02",
            1,
            [[1, "https://example.org/copy"]],
            0,
            [["Step of Erdős problem #7", "https://example.org/step", 0, "2026-01-04"]],
        ],  # fmt: skip
    ]


def test_steps_towards_an_open_version_are_one_line(tmp_path: Path) -> None:
    def step(name: str, day: int) -> Record:
        return at("example", name, title=f"Step {name} of Erdős problem #142", kind="follow_up",
                  parent_id="example:Erdos142.lower", published_at=utc(day))  # fmt: skip

    rows = board(tmp_path, [step("H1", 3), step("H2", 5), step("H3", 4)])["works/1.json"]["142"]
    ((*line, steps),) = rows
    assert line == ["Erdos142.lower", "https://example.org/H2", 0, "2026-01-05", 3, [], 1]
    # The steps themselves, oldest first.
    assert [s[1][-2:] for s in steps] == ["H1", "H3", "H2"]


def test_a_long_list_of_follow_ups_is_cut_and_the_rest_is_in_a_file(tmp_path: Path) -> None:
    records = [at("example", "proof", title="Erdős problem #7", published_at=utc(1))] + [
        at("example", f"f{i}", title=f"Erdős problem #7, step {i}", published_at=utc(1 + i),
           kind="follow_up", parent_id="example:proof")
        for i in range(1, 8)
    ]  # fmt: skip
    out = board(tmp_path, records)
    (line,) = out["works/0.json"]["7"]
    assert (line[4], [f[1][-2:] for f in line[7]]) == (7, ["f1", "f2", "f3", "f4", "f5"])
    assert [f[1][-2:] for f in out["follow-ups/7.json"]["0"]] == ["f6", "f7"]


def test_no_records_no_problems(tmp_path: Path) -> None:
    out = board(tmp_path, [])
    assert out == {"board.json": {"until": "2026-01-20", "sources": [], "last": 0, "problems": []}}
