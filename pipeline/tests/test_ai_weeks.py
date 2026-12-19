"""The file of "Which AI, over time" (spec.md §8.4)."""

from datetime import date
from pathlib import Path

from pipeline import ai_models
from pipeline.ai_weeks import files
from pipeline.tests.factory import utc
from pipeline.tests.test_search import at, sources

EVENTS = [
    {"date": "2025-12-01", "kind": "model", "title": "Before", "url": "https://example.org/a"},
    {"date": "2026-01-06", "kind": "model", "title": "During", "url": "https://example.org/b"},
    {"date": "2026-02-01", "kind": "model", "title": "After", "url": "https://example.org/c"},
]


def many(source: str, prefix: str, n: int, models: list[str], day: int) -> list:
    return [at(source, f"{prefix}{i}", ai_models=models, published_at=utc(day)) for i in range(n)]


def test_weeks(tmp_path: Path) -> None:
    records = [
        # Week of 5 January: Example names Claude 30 times and GPT 10 times (once both).
        *many("example", "c", 30, ["Claude Opus 5.5"], 6),
        *many("example", "g", 9, ["GPT-6.2 Sol"], 7),
        at("example", "both", ai_models=["Claude Opus 5.5", "GPT-6.2 Sol"], published_at=utc(7)),
        at("example", "silent", published_at=utc(7)),
        # Other is small, but counts as much as Example once it has 20.
        *many("other", "g", 20, ["GPT-6.2 Sol"], 8),
        # Week of 12 January: only Example has enough.
        *many("example", "d", 20, ["Claude, version not stated"], 13),
        *many("other", "h", 3, ["GPT-6.2 Sol"], 13),
        # After the last full day: left out.
        *many("other", "late", 30, ["Gemini 4 Neon"], 25),
    ]
    out = files(sources(tmp_path), records, date(2026, 1, 20), ai_models.default(), EVENTS)
    weeks = out["weeks.json"]
    assert weeks["weeks"] == ["2026-01-05", "2026-01-12", "2026-01-19"]
    assert [s["key"] for s in weeks["sources"]] == ["example", "other"]
    assert weeks["companies"] == ["OpenAI", "Anthropic"]
    # Names with no version count for their company, but are not a model of their own.
    assert [m for m, _ in weeks["models"]] == ["GPT-6.2 Sol", "Claude Opus 5.5"]
    example = weeks["perSource"]["example"]
    assert example[0] == [41, 40, [10, 31], [10, 31]]
    assert example[1] == [20, 20, [0, 20], [0, 0]]
    # Each source counts once: OpenAI is (10/40 + 20/20) / 2 of the first week.
    assert weeks["all"][0] == [2, 60, [0.625, 0.3875], [0.625, 0.3875]]
    assert weeks["all"][1] == [1, 20, [0.0, 1.0], [0.0, 0.0]]
    assert weeks["all"][2] == [0, 0, None, None]
    assert [e["title"] for e in weeks["events"]] == ["During"]


def test_no_declared_ai(tmp_path: Path) -> None:
    out = files(sources(tmp_path), [at("example", "a")], date(2026, 1, 20), ai_models.default())
    assert out["weeks.json"]["weeks"] == []
