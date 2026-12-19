from pipeline.crossmatch import keys, match, to_frame
from pipeline.records import Record
from pipeline.tests.factory import record, utc


def at(source: str, source_id: str, **changes: object) -> Record:
    return record(
        source_id, record_id=f"{source}:{source_id}", source=source, source_id=source_id, **changes
    )


def test_own_id_is_a_work_key() -> None:
    assert ("work", "hex:2609.00001") in keys(at("hexagon", "2609.00001"))
    assert ("work", "palomar:palomar-2026-08-08-000001") in keys(
        at("palomar", "PALOMAR-2026-08-08-000001")
    )


def test_aixiv_originals_give_work_keys() -> None:
    links = {
        "https://hexagonmath.org/2610.00216": "hex:2610.00216",
        "https://hexagonmath.org/abs/2610.00216v2": "hex:2610.00216",
        "https://palomar-registry.org/entry.html?id=PALOMAR-2026-08-20-000005&version=1": (
            "palomar:palomar-2026-08-20-000005"
        ),
        "https://github.com/openai/math/blob/d8a8/preprints/Games-September-23-2026/paper.pdf": (
            "openaimath:games-september-23-2026"
        ),
        "https://arxiv.org/abs/2009.03393v3": "arxiv:2009.03393",
        "https://zenodo.org/records/22702735": "doi:10.5281/zenodo.22702735",
        "https://doi.org/10.5281/zenodo.22164901": "doi:10.5281/zenodo.22164901",
    }
    for link, key in links.items():
        assert ("work", key) in keys(at("aixiv", "1", identifiers=[f"original: {link}"])), link
    assert keys(at("aixiv", "1", identifiers=["original: https://example.org/x"])) == {
        ("work", "aixiv:1")
    }


def test_an_arxiv_id_is_a_problem_only_where_the_problem_comes_from_it() -> None:
    assert ("work", "arxiv:2607.26305") in keys(
        at("hexagon", "1", identifiers=["arXiv: 2607.26305"])
    )
    assert ("problem", "arxiv:0805.3777") in keys(
        at("lefttosolve", "1", identifiers=["arXiv: 0805.3777"])
    )


def test_problem_keys_from_identifiers_and_titles() -> None:
    found = keys(
        at(
            "lefttosolve",
            "1",
            title="Erdős Problem #12 and A000045",
            identifiers=[
                "OEIS: A393858",
                "Erdős problem: 548",
                "MathOverflow: 77",
                "Mathematics Stack Exchange: 9",
            ],
        )
    )
    problems = {k for role, k in found if role == "problem"}
    assert problems == {
        "oeis:a393858",
        "erdos:548",
        "mathoverflow:77",
        "mse:9",
        "erdos:12",
        "oeis:a000045",
    }


def test_years_and_names_are_not_erdos_problems() -> None:
    for title in ("An Erdős 1946 conjecture", "The Erdős–Szekeres theorem", "Erdős 548"):
        assert not {k for role, k in keys(at("aixiv", "1", title=title)) if role == "problem"}, (
            title
        )
    assert ("problem", "erdos:548") in keys(at("aixiv", "1", title="Erdos problem 548 revisited"))


def test_a_copy_is_matched_to_its_original_and_named_by_it() -> None:
    original = at("hexagon", "2609.00102", identifiers=["arXiv: 2607.26305"], published_at=utc(5))
    copy = at(
        "aixiv",
        "2609.01184",
        identifiers=["original: https://arxiv.org/abs/2607.26305"],
        published_at=utc(3),
    )
    second = at(
        "aixiv",
        "2610.00001",
        identifiers=["original: https://hexagonmath.org/2609.00102"],
        published_at=utc(8),
    )
    [work] = match([original, copy, second])
    assert work.kind == "work"
    assert work.key == "hex:2609.00102"
    assert work.record_ids == ["aixiv:2609.01184", "hexagon:2609.00102", "aixiv:2610.00001"]
    assert work.first_record_id == "aixiv:2609.01184"
    assert work.aliases == ["arxiv:2607.26305"]


def test_problems_are_one_key_and_never_chained() -> None:
    a = at("lefttosolve", "a", identifiers=["OEIS: A000001"])
    b = at("palomar", "b", title="A000001 and A000002")
    c = at("aixiv", "c", title="On A000002")
    problems = {e.key: e.record_ids for e in match([a, b, c]) if e.kind == "problem"}
    assert problems == {
        "oeis:a000001": ["lefttosolve:a", "palomar:b"],
        "oeis:a000002": ["aixiv:c", "palomar:b"],
    }


def test_only_active_results_on_two_sources_are_kept() -> None:
    one_source = [at("lefttosolve", "a", title="A000001"), at("lefttosolve", "b", title="A000001")]
    assert match(one_source) == []
    withdrawn = at("palomar", "c", title="A000001", status="withdrawn", withdrawn_at=utc(9))
    follow_up = at("palomar", "d", title="A000001", kind="follow_up", parent_id="palomar:x")
    assert match([*one_source, withdrawn, follow_up]) == []
    [problem] = match([*one_source, at("aixiv", "e", title="A000001")])
    assert problem.label == "OEIS A000001"
    assert problem.match_rules == ["exact:oeis"] * 3


def test_a_work_is_never_matched_to_a_problem() -> None:
    paper = at("aixiv", "1", identifiers=["original: https://arxiv.org/abs/0805.3777"])
    problem = at("lefttosolve", "2", identifiers=["arXiv: 0805.3777"])
    assert match([paper, problem]) == []


def test_registry_table() -> None:
    frame = to_frame(
        match([at("lefttosolve", "a", title="A000001"), at("aixiv", "b", title="A000001")])
    )
    assert frame.columns == [
        "kind",
        "key",
        "aliases",
        "label",
        "field",
        "record_ids",
        "first_record_id",
        "match_rules",
    ]
    assert frame.height == 1
    assert to_frame([]).height == 0
