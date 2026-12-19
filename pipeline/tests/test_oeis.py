"""The files of the OEIS strip (spec.md §8.4)."""

from pathlib import Path

from pipeline.oeis import files, sequences
from pipeline.tests.factory import utc
from pipeline.tests.test_search import at, sources


def test_a_sequence_is_named_in_identifiers_or_title() -> None:
    assert sequences(at("example", "a", identifiers=["OEIS: A000108"])) == {108}
    assert sequences(at("example", "b", title="A bound for A285680")) == {285680}


def test_sequences_are_counted_by_block(tmp_path: Path) -> None:
    records = [
        at("example", "a", identifiers=["OEIS: A000108"]),
        at("example", "b", identifiers=["OEIS: A000108"]),
        at("other", "c", identifiers=["OEIS: A000108"]),
        at("example", "d", identifiers=["OEIS: A000045"]),
        at("example", "e", identifiers=["OEIS: A285680"]),
        at("example", "late", identifiers=["OEIS: A400000"], published_at=utc(25)),
    ]
    out = files(sources(tmp_path), records, utc(20).date())
    strip = out["strip.json"]
    assert (strip["last"], strip["sequences"], strip["several"]) == (285680, 3, 1)
    assert strip["blocks"] == [
        [0, 2, 1, 4, [[0, 2], [1, 1]], 108],
        [285, 1, 0, 1, [[0, 1]], 285680],
    ]
    assert out["blocks/0.json"] == {"0": [[108, [[0, 2], [1, 1]]], [45, [[0, 1]]]]}
    assert out["blocks/28.json"] == {"285": [[285680, [[0, 1]]]]}
