"""The file of "Models and tools named together" (spec.md §8.4)."""

from datetime import date
from pathlib import Path

from pipeline import ai_models
from pipeline.ai_pairs import files
from pipeline.tests.factory import utc
from pipeline.tests.test_search import at, sources


def test_pairs(tmp_path: Path) -> None:
    records = [
        at("example", "a", ai_models=["Claude Opus 5.5", "Claude Code"], published_at=utc(6)),
        at("example", "b", ai_models=["claude-opus-5-5", "claude-code"], published_at=utc(7)),
        # Two setups listed side by side: every pair counts, Opus with Codex too.
        at(
            "other",
            "c",
            ai_models=["Claude Opus 5.5", "Claude Code", "GPT-6.2 Astra", "Codex"],
            published_at=utc(5),
        ),
        # One name alone counts, and makes no pair.
        at("other", "d", ai_models=["Codex"], published_at=utc(8)),
        # A company's name alone names no model or tool; nothing named, nothing counted.
        at("other", "e", ai_models=["OpenAI", "Claude Opus 5.5"], published_at=utc(8)),
        at("other", "f", ai_models=["Something unknown"], published_at=utc(8)),
        at("other", "g", published_at=utc(8)),
        # Withdrawn, or after the last full day: left out.
        at(
            "other",
            "h",
            ai_models=["Codex", "GPT-6.2 Sol"],
            status="withdrawn",
            withdrawn_at=utc(9),
            published_at=utc(8),
        ),
        at("other", "i", ai_models=["Codex", "GPT-6.2 Sol"], published_at=utc(25)),
    ]
    out = files(sources(tmp_path), records, date(2026, 1, 20), ai_models.default())["pairs.json"]
    names = [n["name"] for n in out["nodes"]]
    assert names == ["Claude Opus 5.5", "Claude Code", "Codex", "GPT-6.2 Astra"]
    opus = out["nodes"][0]
    assert opus == {
        "name": "Claude Opus 5.5",
        "company": "Anthropic",
        "kind": "model",
        "count": 4,
        "first": "2026-01-05",
        "platforms": [["Example", 2], ["Other", 2]],
    }
    assert out["nodes"][2]["kind"] == "tool"
    links = {(names[a], names[b]): c for a, b, c in out["links"]}
    assert links[("Claude Opus 5.5", "Claude Code")] == 3
    assert links[("Claude Opus 5.5", "Codex")] == 1
    assert len(links) == 6
    assert out["links"][0][2] == 3  # strongest first
    # Three contributions name more than one; two of them, one company only.
    assert (out["several"], out["oneCompany"]) == (3, 2)


def test_no_names(tmp_path: Path) -> None:
    out = files(sources(tmp_path), [at("example", "a")], date(2026, 1, 20), ai_models.default())
    assert out["pairs.json"]["nodes"] == [] and out["pairs.json"]["links"] == []
