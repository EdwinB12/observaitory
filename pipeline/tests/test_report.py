import json
from pathlib import Path

import pytest

from pipeline.report import body, dropped, main, needs_review


def entry(
    before: int, after: int, error: str | None = None, warnings: tuple[str, ...] = ()
) -> dict[str, object]:
    return {
        "name": "Example",
        "before": before,
        "after": after,
        "changed": 3,
        "error": error,
        "warnings": list(warnings),
    }


def test_a_drop_over_ten_percent_needs_review() -> None:
    assert not dropped(entry(100, 90))
    assert dropped(entry(100, 89))
    assert not dropped(entry(0, 0))
    assert not dropped(entry(5, 500))
    assert needs_review({"a": entry(10, 10), "b": entry(100, 80)})
    assert not needs_review({"a": entry(10, 10)})


def test_a_failed_source_needs_review() -> None:
    assert needs_review({"a": entry(10, 10), "b": entry(10, 10, error="timed out")})


def test_the_body_lists_every_source() -> None:
    text = body({"a": entry(1000, 1200), "b": entry(50, 50, error="timed out")})
    assert "| Example | ok | 1,000 | 1,200 | +200 | 3 |" in text
    assert "| Example | **failed** | 50 | 50 | +0 | 3 |" in text


def test_the_body_says_first_whether_and_why_the_pr_is_held() -> None:
    assert "merges by itself" in body({"a": entry(10, 10)})
    text = body({"a": entry(100, 10), "b": entry(50, 50, error="timed out")})
    assert "merges by itself" not in text
    held, table = text.split("| Source |")
    assert "waits for the maintainer" in held
    assert "- **Example** dropped by more than 10%." in held
    assert "- **Example** failed: `timed out`" in held
    assert "dropped by more than 10%" in table


def test_warnings_are_shown_but_do_not_hold_the_pr() -> None:
    summary = {"a": entry(10, 10, warnings=("x1: unknown status 'odd', counted",))}
    assert not needs_review(summary)
    text = body(summary)
    assert "- Example: `x1: unknown status 'odd', counted`" in text
    assert "merges by itself" in text
    assert "Warnings" not in body({"a": entry(10, 10)})


def test_many_warnings_are_cut_short() -> None:
    text = body({"a": entry(10, 10, warnings=tuple(f"w{i}" for i in range(13)))})
    assert "`w9`" in text and "`w10`" not in text
    assert "3 more in the Actions log" in text


def test_text_from_outside_cannot_format_the_pr() -> None:
    text = body({"a": entry(10, 10, error="bad `x`\n\n# @someone")})
    assert "failed: `bad 'x' # @someone`" in text


def test_main_writes_the_body_and_says_if_review_is_needed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    summary = tmp_path / "summary.json"
    summary.write_text(json.dumps({"a": entry(100, 10)}))
    assert main([str(summary), str(tmp_path / "body.md")]) == 0
    assert capsys.readouterr().out == "review=true\n"
    assert "dropped by more than 10%" in (tmp_path / "body.md").read_text()
