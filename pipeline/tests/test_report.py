import json
from pathlib import Path

import pytest

from pipeline.report import body, dropped, main, needs_review


def entry(before: int, after: int, error: str | None = None) -> dict[str, object]:
    return {"name": "Example", "before": before, "after": after, "changed": 3, "error": error}


def test_a_drop_over_ten_percent_needs_review() -> None:
    assert not dropped(entry(100, 90))
    assert dropped(entry(100, 89))
    assert not dropped(entry(0, 0))
    assert not dropped(entry(5, 500))
    assert needs_review({"a": entry(10, 10), "b": entry(100, 80)})
    assert not needs_review({"a": entry(10, 10)})


def test_the_body_lists_every_source() -> None:
    text = body({"a": entry(1000, 1200), "b": entry(50, 50, error="timed out | twice")})
    assert "| Example | ok | 1,000 | 1,200 | +200 | 3 |" in text
    assert "failed: timed out \\| twice" in text
    assert "merges by itself" in text
    assert "waits for the maintainer" in body({"a": entry(100, 10)})


def test_main_writes_the_body_and_says_if_review_is_needed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    summary = tmp_path / "summary.json"
    summary.write_text(json.dumps({"a": entry(100, 10)}))
    assert main([str(summary), str(tmp_path / "body.md")]) == 0
    assert capsys.readouterr().out == "review=true\n"
    assert "dropped by more than 10%" in (tmp_path / "body.md").read_text()
