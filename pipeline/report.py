"""Turns a run's summary into the body of its data PR, and says if it needs review.

`python -m pipeline.report SUMMARY BODY` writes BODY and prints `review=true` or
`review=false`, which `update.yml` reads. A source that failed, or whose number of contributions
dropped by more than 10%, holds the PR for the maintainer (spec §10).
"""

import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

DROP = 0.10
# Enough to see what is wrong; the Actions log has them all.
WARNINGS_SHOWN = 10


def dropped(entry: Mapping[str, Any]) -> bool:
    """Whether the number of contributions fell by more than 10% in this run."""
    before, after = entry["before"], entry["after"]
    return before > 0 and (before - after) / before > DROP


def needs_review(summary: Mapping[str, Mapping[str, Any]]) -> bool:
    return any(entry["error"] is not None or dropped(entry) for entry in summary.values())


def _quoted(text: str) -> str:
    """Text from outside as code on one line, so that it cannot format the PR or notify anyone."""
    return "`" + " ".join(text.replace("`", "'").split())[:300] + "`"


def _reasons(summary: Mapping[str, Mapping[str, Any]]) -> list[str]:
    """Why the PR is held, one line for each source and reason."""
    lines = []
    for entry in summary.values():
        if entry["error"] is not None:
            lines.append(f"- **{entry['name']}** failed: {_quoted(entry['error'])}")
        if dropped(entry):
            lines.append(f"- **{entry['name']}** dropped by more than 10%.")
    return lines


def _warnings(summary: Mapping[str, Mapping[str, Any]]) -> list[str]:
    lines = []
    for entry in summary.values():
        warnings = entry["warnings"]
        lines += [f"- {entry['name']}: {_quoted(w)}" for w in warnings[:WARNINGS_SHOWN]]
        if (more := len(warnings) - WARNINGS_SHOWN) > 0:
            lines.append(f"- {entry['name']}: {more:,} more in the Actions log.")
    return lines


def body(summary: Mapping[str, Mapping[str, Any]]) -> str:
    """The PR description: whether it is held and why, the warnings, and a table of every
    source's status and number of contributions."""
    lines = ["Written by `update.yml`.", ""]
    if reasons := _reasons(summary):
        lines += [
            "**This PR waits for the maintainer:**",
            "",
            *reasons,
            "",
            "No new data is fetched while it is open. Once it is merged or closed, the next run "
            "catches up on what was missed.",
            "",
        ]
    else:
        lines += ["This PR merges by itself once `CI` passes.", ""]
    if warnings := _warnings(summary):
        lines += ["**Warnings:**", "", *warnings, ""]
    lines += [
        "| Source | Status | Contributions before | After | Change | Records changed |",
        "|---|---|--:|--:|--:|--:|",
    ]
    for entry in summary.values():
        status = "ok" if entry["error"] is None else "**failed**"
        if dropped(entry):
            status += ", **dropped by more than 10%**"
        change = entry["after"] - entry["before"]
        lines.append(
            f"| {entry['name']} | {status} | {entry['before']:,} | {entry['after']:,} "
            f"| {change:+,} | {entry['changed']:,} |"
        )
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print("usage: python -m pipeline.report SUMMARY BODY", file=sys.stderr)
        return 2
    summary = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    Path(args[1]).write_text(body(summary), encoding="utf-8")
    print(f"review={'true' if needs_review(summary) else 'false'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
