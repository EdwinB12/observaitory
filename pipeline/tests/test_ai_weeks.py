"""The file of "Which model, over time" (spec.md §8.4)."""

from datetime import date
from pathlib import Path

from pipeline import ai_models
from pipeline.ai_weeks import COMPANIES, _vague, files
from pipeline.tests.factory import utc
from pipeline.tests.test_search import at, sources


def many(source: str, prefix: str, n: int, models: list[str], day: int) -> list:
    return [at(source, f"{prefix}{i}", ai_models=models, published_at=utc(day)) for i in range(n)]


def test_weeks(tmp_path: Path) -> None:
    records = [
        # Week of 5 January: Example names Claude 30 times and GPT 10 times (once both).
        *many("example", "c", 30, ["Claude Opus 5.5"], 6),
        *many("example", "g", 9, ["GPT-6.2 Sol"], 7),
        at("example", "both", ai_models=["Claude Opus 5.5", "GPT-6.2 Sol"], published_at=utc(7)),
        at("example", "silent", published_at=utc(7)),
        *many("other", "g", 20, ["GPT-6.2 Sol"], 8),
        # Week of 12 January: Other alone has too few.
        *many("example", "d", 20, ["Claude, version not stated"], 13),
        *many("other", "h", 3, ["GPT-6.2 Sol"], 13),
        # After the last full day: left out.
        *many("other", "late", 30, ["Gemini 4 Neon"], 25),
    ]
    out = files(sources(tmp_path), records, date(2026, 1, 20), ai_models.default())
    weeks = out["weeks.json"]
    assert weeks["weeks"] == ["2026-01-05", "2026-01-12", "2026-01-19"]
    assert [s["key"] for s in weeks["sources"]] == ["example", "other"]
    # The most named first, then what is left out, so that shares add up to 100%.
    assert weeks["companies"] == ["Anthropic", "OpenAI", "Other companies"]
    assert [m for m, _ in weeks["models"]] == [
        "GPT-6.2 Sol",
        "Claude Opus 5.5",
        "Version not stated",
        "Other models",
    ]
    example = weeks["perSource"]["example"]
    assert example[0] == [41, 40, [31, 10, 0], [10, 31, 0, 0]]
    assert example[1] == [20, 20, [20, 0, 0], [0, 0, 20, 0]]
    # Every name counts the same, whatever its source.
    assert weeks["all"][0] == [61, 60, [31, 30, 0], [30, 31, 0, 0]]
    assert weeks["all"][1] == [23, 23, [20, 3, 0], [3, 0, 20, 0]]
    assert weeks["all"][2] == [0, 0, [0, 0, 0], [0, 0, 0, 0]]


def test_names_outside_the_lines_are_counted(tmp_path: Path) -> None:
    catalogue = ai_models.default()
    names = {
        n.company: n.name
        for n in catalogue.names
        if n.kind == "model"
        and not _vague(n)
        and [f.name for f in ai_models.classify(catalogue, [n.name]).names] == [n.name]
    }
    assert len(names) > COMPANIES
    records = [
        r for i, m in enumerate(names.values()) for r in many("example", f"{i}-", 20 + i, [m], 6)
    ]
    weeks = files(sources(tmp_path), records, date(2026, 1, 11), catalogue)["weeks.json"]
    _, named, by_company, by_model = weeks["all"][0]
    assert by_company[-1] > 0
    assert sum(by_company) == sum(by_model) == named == len(records)


def test_no_declared_ai(tmp_path: Path) -> None:
    out = files(sources(tmp_path), [at("example", "a")], date(2026, 1, 20), ai_models.default())
    assert out["weeks.json"]["weeks"] == []
