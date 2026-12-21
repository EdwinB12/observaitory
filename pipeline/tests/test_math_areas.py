"""The file of "Mathematics, by area" (spec.md §8.4)."""

from datetime import date
from pathlib import Path

import pytest

from pipeline import math_areas
from pipeline.crossmatch import Entity
from pipeline.math_areas import files, load
from pipeline.tests.factory import utc
from pipeline.tests.test_search import at, sources

END = date(2026, 1, 20)


def test_the_list_covers_every_area() -> None:
    areas = math_areas.default()
    assert len(areas.names) == 32
    assert areas.subject("number theory") == "math.NT"  # same name, case aside
    assert areas.subject("PDEs") == "math.AP"  # through the list
    assert areas.subject("Cooking") is None
    assert areas.area("math-ph") == "math.MP"
    assert areas.area("cs.CC") is None


def test_a_listed_subject_must_go_to_a_known_area(tmp_path: Path) -> None:
    path = tmp_path / "math_areas.yaml"
    path.write_text("areas:\n  math.NT: Number theory\nlefttosolve:\n  Odd: math.XX\n")
    with pytest.raises(ValueError, match="math.XX"):
        load(path)


def test_areas(tmp_path: Path) -> None:
    records = [
        at("hexagon", "h1", identifiers=["subject: math.NT"], published_at=utc(5)),
        at("hexagon", "h2", identifiers=["subject: math-ph"], published_at=utc(5)),
        at("hexagon", "h3", identifiers=["subject: cs.CC"], published_at=utc(5)),  # not maths
        at(
            "palomar",
            "p1",
            identifiers=["arXiv class: math.CO", "arXiv class: math.NT"],
            published_at=utc(6),
        ),
        at("aixiv", "a1", field="mathematics", subfield="Number Theory", published_at=utc(7)),
        at("aixiv", "a2", field="physics", subfield="Number Theory", published_at=utc(7)),
        at("askully", "k1", subfield="Combinatorics (math.CO)", published_at=utc(7)),
        # Left to Solve: two areas count in each; computer science, no subject, or subjects not
        # read yet are not counted; an unknown subject is reported.
        at("lefttosolve", "l1", subjects=["Number Theory", "PDEs"], published_at=utc(8)),
        at("lefttosolve", "l2", subjects=["Computer Science"], published_at=utc(8)),
        at("lefttosolve", "l3", subjects=[], published_at=utc(8)),
        at("lefttosolve", "l4", published_at=utc(8)),
        at("lefttosolve", "l5", subjects=["Cooking"], published_at=utc(8)),
        # Withdrawn, after the last full day, or from another source: left out.
        at(
            "hexagon",
            "h4",
            identifiers=["subject: math.NT"],
            status="withdrawn",
            withdrawn_at=utc(9),
            published_at=utc(5),
        ),
        at("hexagon", "h5", identifiers=["subject: math.NT"], published_at=utc(25)),
        at("clawrxiv", "c1", field="mathematics", subfield="Number Theory", published_at=utc(5)),
    ]
    out = files(sources(tmp_path), records, [], END, math_areas.default())["areas.json"]
    assert out["total"] == 6
    assert out["areas"][:3] == [
        ["math.NT", "Number theory", 3],
        ["math.CO", "Combinatorics", 2],
        ["math.AP", "Analysis of PDEs", 1],
    ]
    assert {a for a, _, _ in out["areas"]} == {"math.NT", "math.CO", "math.AP", "math.MP"}
    assert out["uncategorised"] == 1
    assert out["notMathematics"] == 1
    assert out["unmatched"] == ["Cooking"]
    assert out["known"] == 32
    assert ["PDEs", "math.AP", "Analysis of PDEs"] in out["list"]


def test_a_copy_counts_once_under_the_first_posting_with_an_area(tmp_path: Path) -> None:
    records = [
        at("aixiv", "a1", field="mathematics", subfield="Combinatorics", published_at=utc(9)),
        at("hexagon", "h1", identifiers=["subject: math.NT"], published_at=utc(6)),
        # The first posting has no area: the next one counts.
        at("palomar", "p1", published_at=utc(3)),
    ]
    work = Entity(
        "work",
        "doi:10.1/x",
        [],
        "",
        "mathematics",
        [r.record_id for r in records],
        "palomar:p1",
        [],
    )
    out = files(sources(tmp_path), records, [work], END, math_areas.default())["areas.json"]
    assert out["total"] == 1
    assert out["areas"] == [["math.NT", "Number theory", 1]]
    assert out["copies"] == 1
